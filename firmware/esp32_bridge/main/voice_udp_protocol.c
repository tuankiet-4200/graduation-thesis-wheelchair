#include "voice_udp_protocol.h"
#include "cJSON.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

/* cJSON is the installed ESP-IDF json component, also compiled in host tests.
 * Its permissive numeric/control-string syntax needs this bounded preflight.
 * Every numeric field in this protocol is an unsigned JSON INTEGER. */
static bool preflight(const unsigned char *p, size_t n)
{
    bool string=false; unsigned depth=0;
    for(size_t i=0;i<n;++i) {
        unsigned char c=p[i];
        if(c==0 || c>127 || (c<32 && c!='\t' && c!='\r' && c!='\n')) return false;
        if(string) {
            if(c<32) return false;
            if(c=='\\') {
                if(++i>=n) return false;
                c=p[i];
                if(c=='u') {
                    if(i+4>=n) return false;
                    bool zero=true;
                    for(unsigned j=1;j<=4;++j) {
                        unsigned char h=p[i+j];
                        if(!((h>='0'&&h<='9')||(h>='a'&&h<='f')||(h>='A'&&h<='F'))) return false;
                        if(h!='0') zero=false;
                    }
                    if(zero) return false; /* cJSON strings cannot represent embedded NUL. */
                    i+=4;
                } else if(strchr("\"\\/bfnrt",(int)c)==NULL) return false;
            } else if(c=='"') string=false;
        } else if(c=='"') string=true;
        else if(c=='{' || c=='[') { if(++depth>4) return false; }
        else if(c=='}' || c==']') { if(depth==0) return false; --depth; }
        else if(c=='-' || c=='+' || c=='.') return false;
        else if(c>='0' && c<='9') {
            size_t begin=i;
            while(i+1<n && p[i+1]>='0' && p[i+1]<='9') ++i;
            if(i>begin && p[begin]=='0') return false;
            if(i+1<n && strchr(",}] \t\r\n",(int)p[i+1])==NULL) return false;
        }
    }
    return !string && depth==0;
}
static const cJSON *field(const cJSON *o,const char *key) { return cJSON_GetObjectItemCaseSensitive(o,key); }
static bool text(const cJSON *v,const char *s) { return cJSON_IsString(v) && strcmp(v->valuestring,s)==0; }
static bool id(const cJSON *v)
{
    if(!cJSON_IsString(v) || strlen(v->valuestring)!=32) return false;
    bool nonzero=false;
    for(unsigned i=0;i<32;++i) {
        char c=v->valuestring[i];
        if(!((c>='0'&&c<='9')||(c>='a'&&c<='f'))) return false;
        if(c!='0') nonzero=true;
    }
    return nonzero;
}
static bool number(const cJSON *v,uint32_t minimum,uint32_t *out)
{
    if(!cJSON_IsNumber(v) || !isfinite(v->valuedouble) || v->valuedouble<minimum ||
       v->valuedouble>UINT32_MAX || floor(v->valuedouble)!=v->valuedouble) return false;
    *out=(uint32_t)v->valuedouble; return true;
}
static bool unique(const cJSON *o)
{
    for(const cJSON *a=o->child;a;a=a->next) {
        if(cJSON_IsObject(o))
            for(const cJSON *b=a->next;b;b=b->next)
                if(strcmp(a->string,b->string)==0) return false;
        if((cJSON_IsObject(a)||cJSON_IsArray(a)) && !unique(a)) return false;
    }
    return true;
}
static bool keys(const cJSON *o,const char *const *names,unsigned count)
{
    if(!cJSON_IsObject(o)) return false;
    unsigned found=0;
    for(const cJSON *v=o->child;v;v=v->next) {
        bool known=false;
        for(unsigned i=0;i<count;++i) if(strcmp(v->string,names[i])==0) known=true;
        if(!known) return false;
        ++found;
    }
    return found==count;
}
/* 0: drop; 1: trusted header, invalid schema; 2: full valid request. */
unsigned vudp_decode(const void *raw,size_t n,vudp_request_t *r)
{
    if(n==0 || n>VUDP_MAX_PACKET || !preflight(raw,n)) return 0;
    char buffer[VUDP_MAX_PACKET+1]; memcpy(buffer,raw,n); buffer[n]='\0';
    cJSON *o=cJSON_ParseWithLengthOpts(buffer,n+1,NULL,true);
    if(!o) return 0;
    unsigned result=0; uint32_t version=0;
    if(!cJSON_IsObject(o)||!unique(o)||!id(field(o,"session")) ||
       !number(field(o,"request"),1,&r->request) ||
       !(text(field(o,"source"),"VOICE")||text(field(o,"source"),"HAND")) ||
       !field(o,"v") || !field(o,"type")) goto done;
    memcpy(r->session,field(o,"session")->valuestring,33);
    r->voice=text(field(o,"source"),"VOICE"); result=1;
    if(!number(field(o,"v"),1,&version) || version>2) goto done;
    r->version=version;
    const char *const names[]={"OPEN","START","KEEP","STOP","CLOSE","QUERY_STATUS","MODE_REQUEST"};
    unsigned kind=0;
    for(;kind<7;++kind) if(text(field(o,"type"),(version==2 && kind==0)?"ARM":names[kind])) break;
    if(kind==7 || (kind>=5 && version!=2)) goto done;
    r->type=(vudp_type_t)kind;
    const char *base[]={"v","type","source","session","request","token","command","elapsed"};
    unsigned count=5;
    if(r->type==VUDP_MODE){
        base[5]="mode";count=6;
        if(text(field(o,"mode"),"HAND"))r->command=1;
        else if(text(field(o,"mode"),"VOICE"))r->command=4;
        else goto done;
    }
    if(r->type==VUDP_START || r->type==VUDP_KEEP) {
        if(!id(field(o,"token"))) goto done;
        memcpy(r->token,field(o,"token")->valuestring,33); count=7;
        if(version==2){
            if(!number(field(o,"elapsed"),0,&r->elapsed) || r->elapsed>5000u)goto done;
            count=8;
        }
    }
    if(r->type==VUDP_KEEP) {
        base[6]="active";
        if(!number(field(o,"active"),1,&r->active)) goto done;
    }
    if(!keys(o,base,count)) goto done;
    if(r->type==VUDP_START) {
        const cJSON *c=field(o,"command");
        const char *const intents[]={"FORWARD","BACKWARD","TURN_LEFT","TURN_RIGHT"};
        unsigned i=0;
        for(;i<4;++i) if(text(field(c,"intent"),intents[i])) break;
        if(i==4) goto done;
        const char *ckeys[]={"intent",i<2?"continuous":"angle_deg"};
        if(!keys(c,ckeys,2)) goto done;
        uint32_t angle=0;
        if(i<2 ? !cJSON_IsTrue(field(c,"continuous")) :
           (!number(field(c,"angle_deg"),1,&angle)||angle!=90)) goto done;
        r->command=i+1;
    }
    result=2;
done:
    cJSON_Delete(o); return result;
}
static bool same_peer(vudp_peer_t a,vudp_peer_t b) { return a.ip==b.ip && a.port==b.port; }
static void retire(vudp_t *s)
{
    if(s->bound) {
        memcpy(s->retired[s->retired_next],s->session,33);
        s->retired_next=(s->retired_next+1)%VUDP_HISTORY;
    }
    s->bound=false;
}
void vudp_reset(vudp_t *s) { retire(s); memset(s->seen,0,sizeof s->seen); s->watermark=0; s->seen_next=0; }
static void remember(vudp_t *s,const vudp_request_t *r)
{
    s->seen[s->seen_next]=*r; s->seen_next=(s->seen_next+1)%VUDP_HISTORY; s->watermark=r->request;
}
static bool same_request(const vudp_request_t *a,const vudp_request_t *b)
{
    return a->type==b->type && a->command==b->command && a->active==b->active &&
           strcmp(a->token,b->token)==0; /* binding already establishes source/session */
}
size_t vudp_receive(vudp_t *s,const void *raw,size_t n,vudp_peer_t peer,uint32_t now,
                    char *response,size_t capacity)
{
    vudp_request_t r={0}; ++s->received;
    unsigned decoded=vudp_decode(raw,n,&r);
    const char *authority="REJECTED",*reason="BAD_PACKET";
    if(decoded<2) { ++s->malformed; if(decoded==0) return 0; goto reply; }
    if(r.version!=1){reason="VERSION";goto reply;}
    if(!r.voice) { reason="WRONG_SOURCE"; goto reply; }
    if(r.type==VUDP_STOP) {
        /* Only local bookkeeping. This is NOT a stop acknowledgement from STM32. */
        vudp_reset(s); ++s->local_stops; authority="STOPPED"; reason="LOCAL_ONLY"; goto reply;
    }
    if(s->bound && (uint32_t)(now-s->seen_ms)>=VUDP_SESSION_MS) vudp_reset(s);
    if(r.type==VUDP_OPEN) {
        if(r.request!=1) { reason="OPEN_REQUEST_MUST_BE_ONE"; goto reply; }
        for(unsigned i=0;i<VUDP_HISTORY;++i)
            if(strcmp(r.session,s->retired[i])==0) { reason="STALE_SESSION"; goto reply; }
        if(s->bound && strcmp(s->session,r.session)==0) {
            reason=same_peer(s->peer,peer)?"DUPLICATE":"PEER_MISMATCH"; goto reply;
        }
        vudp_reset(s); s->peer=peer; memcpy(s->session,r.session,33);
        s->bound=true; s->seen_ms=now; remember(s,&r); ++s->opens;
        authority="NOT_AUTHORIZED"; reason="INHIBITED"; goto reply;
    }
    if(!s->bound || strcmp(s->session,r.session)!=0) { reason="STALE_SESSION"; goto reply; }
    if(!same_peer(s->peer,peer)) { reason="PEER_MISMATCH"; goto reply; }
    for(unsigned i=0;i<VUDP_HISTORY;++i)
        if(s->seen[i].request==r.request) {
            reason=same_request(&s->seen[i],&r)?"DUPLICATE":"ID_REUSE"; goto reply;
        }
    if(r.request<=s->watermark) { reason="STALE_REQUEST"; goto reply; }
    remember(s,&r);
    if(r.type==VUDP_CLOSE) { vudp_reset(s); authority="CLOSED"; reason="OK"; goto reply; }
    reason="INHIBITED"; /* START/KEEP never issue tokens, authorize, execute or forward. */
reply:
    if(strcmp(authority,"REJECTED")==0) ++s->rejected;
    int length=snprintf(response,capacity,
        "{\"v\":1,\"kind\":\"MOCK_ONLY\",\"bridge\":\"RECEIVED\",\"session\":\"%s\","
        "\"request\":%lu,\"source\":\"%s\",\"status\":\"%s\",\"authority\":\"%s\","
        "\"reason\":\"%s\",\"mode\":\"OFF\",\"state\":\"IDLE\",\"active\":0,\"token\":\"\"}",
        r.session,(unsigned long)r.request,r.voice?"VOICE":"HAND",
        strcmp(authority,"REJECTED")==0?"REJECT":"ACK",authority,reason);
    return length>0 && (size_t)length<capacity && (size_t)length<=VUDP_MAX_PACKET ? (size_t)length : 0;
}
