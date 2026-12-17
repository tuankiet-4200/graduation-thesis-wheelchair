"""Pure decoder for the approved Hand reject snapshot. No IO or control actions."""
import re

BITS=('radio_healthy','RF_context_present','RF_challenge_fresh_lt120ms',
      'mailbox_available','IMU_snapshot_ready','IMU_have_sample','IMU_sample_age_le60ms',
      'gesture_state_valid','not_transitioning','neutral_command_zero')
STATES={0:'INVALID',1:'AMBIGUOUS',2:'NEUTRAL',3:'FORWARD',4:'BACKWARD',5:'LEFT',6:'RIGHT'}
BUTTON={0:'NEED_RELEASE',1:'RELEASED',2:'HELD'}

def decode(line):
 result=dict(scope='Current reject snapshot only; does not establish any previous failure cause',raw_line=line.strip(),diagnostic_status='INCOMPLETE',failed_predicates=None)
 base=re.search(r'CLICK REJECT t=(\d+) p=(\d+) g=(\d+) total=(\d+) n=(\d+) why=ELIGIBILITY_LOST',line)
 if not base:return result
 result.update(dict(zip(('observer_ms','observer_press_elapsed_ms','reject_gap_field_ms','gesture_elapsed_ms','completed_clicks'),map(int,base.groups()))))
 match=re.search(r'\be=([0-9a-fA-F]+) ra=(\d+) sa=(\d+) st=(\d+) db=(\d+)/(\d+)/(\d+) a=(\d+)/(\d+) hold=(\d+)\b',line)
 if not match:return result
 mask=int(match[1],16);ra,sa,state,tc,db0,db1,a0,a1,hold=map(int,match.groups()[1:])
 if mask>0x3ff or any(v not in BUTTON for v in (tc,db0,db1)) or any(v not in (0,1) for v in (a0,a1,hold)):
  result['diagnostic_status']='MALFORMED';return result
 predicates={name:bool(mask&(1<<i)) for i,name in enumerate(BITS)}
 result.update(diagnostic_status='COMPLETE' if mask!=0x3ff else 'INCONSISTENT_ALL_PASS_ON_REJECT',predicate_mask=hex(mask),predicates=predicates,failed_predicates=[k for k,v in predicates.items() if not v],RF_challenge_age_ms=ra,IMU_sample_age_ms=sa,mailbox_available=predicates['mailbox_available'],gesture_state_value=state,gesture_state=STATES.get(state,'OUT_OF_RANGE'),debounce=dict(click_observer=BUTTON[tc],ordinary_before=BUTTON[db0],ordinary_after=BUTTON[db1]),ordinary_active_before=bool(a0),ordinary_active_after=bool(a1),mode_control_hold=bool(hold),snapshot_fields_are_from_successful_mailbox_read=predicates['mailbox_available'])
 return result

def summary(result):
 if result['diagnostic_status'] not in ('COMPLETE','INCONSISTENT_ALL_PASS_ON_REJECT'):return 'ELIGIBILITY_LOST: predicate snapshot '+result['diagnostic_status']+'; exact failed predicate unavailable. Raw evidence retained.'
 failed=', '.join(result['failed_predicates']) or 'INCONSISTENT all-pass mask; cause unresolved'
 state=result['gesture_state']+(' (untrusted/default fields: mailbox unavailable)' if not result['mailbox_available'] else '')
 return ('ELIGIBILITY_LOST — failed: '+failed+'; RF age='+str(result['RF_challenge_age_ms'])+'ms; IMU age='+str(result['IMU_sample_age_ms'])+'ms; mailbox='+str(result['mailbox_available'])+'; state='+state+'; debounce='+str(result['debounce'])+'. No retry; previous failure cause is not inferred.')
