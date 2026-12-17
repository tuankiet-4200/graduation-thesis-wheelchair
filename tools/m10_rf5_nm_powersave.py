"""Pure interpretation of nmcli powersave enum output; never changes settings."""
import argparse,re,sys
VALUES={'default':0,'ignore':1,'disable':2,'enable':3}
def parse_profile(raw):
 text=raw.strip().lower()
 if text in VALUES:return VALUES[text]
 if text in ('0','1','2','3'):return int(text)
 number_first=re.fullmatch(r'([0-3])[ \t]*\((default|ignore|disable|enable)\)',text)
 name_first=re.fullmatch(r'(default|ignore|disable|enable)[ \t]*\(([0-3])\)',text)
 if number_first:number,label=number_first.groups()
 elif name_first:label,number=name_first.groups()
 else:raise ValueError('Unknown/multivalue NetworkManager powersave representation: '+repr(raw))
 if VALUES[label]!=int(number):raise ValueError('Contradictory NetworkManager powersave enum: '+repr(raw))
 return int(number)
def require_disabled(raw):
 value=parse_profile(raw)
 if value!=2:raise ValueError('Profile powersave must be disable(2); got '+repr(raw))
 return value
def main():
 parser=argparse.ArgumentParser();parser.add_argument('value');a=parser.parse_args()
 try:require_disabled(a.value)
 except ValueError as exc:print('PROFILE POWERSAVE REJECTED: '+str(exc),file=sys.stderr);raise SystemExit(1)
 print('PROFILE POWERSAVE PASS: disable (2); actual runtime power-save-off check still required.')
if __name__=='__main__':main()
