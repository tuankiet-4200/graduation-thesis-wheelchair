"""Whole-utterance alias regression. Fake owner/session only, no microphone/UDP."""
import ast
from pathlib import Path
import unittest
import test_interactive as base
from voice_control.core import Parser,Session,Intent

ROOT=Path(__file__).resolve().parents[1]
ALIASES={'FORWARD':('forward','go forward','go straight'),
         'BACKWARD':('backward','backwards','go back'),
         'TURN_LEFT':('turn left','left'),'TURN_RIGHT':('turn right','right'),'STOP':('stop',)}

class AliasParserTests(unittest.TestCase):
    def test_exact_whitelist_is11_phrases_five_intents(self):
        p=Parser();expected={a:intent for intent,rows in ALIASES.items() for a in rows}
        self.assertEqual({a:c.intent.value for a,c in p.commands.items()},expected)
        self.assertEqual(set(c.intent for c in p.commands.values()),set(Intent))
        for alias,intent in expected.items():
            c=p.parse(' \t'+alias.upper()+'.\n');self.assertEqual(c.intent.value,intent)
            self.assertEqual(c,p.parse(alias+'!'))
            self.assertEqual(c.continuous,intent in ('FORWARD','BACKWARD'))
            self.assertEqual(c.angle_deg,90 if intent.startswith('TURN_') else None)
    def test_movement_aliases_require_explicit_confirmation(self):
        for intent,rows in ALIASES.items():
            if intent=='STOP':continue
            for text in rows:
                s=Session();s.recognize(text);self.assertEqual(s.state,'PENDING_CONFIRMATION');self.assertFalse(s.sink.events)
                self.assertTrue(s.confirm(s.pending_id));self.assertEqual(s.sink.events[-1]['intent'],intent)
                self.assertFalse(s.confirm(s.pending_id))
    def test_negation_and_extra_words_never_match(self):
        p=Parser()
        for alias in p.commands:
            for text in ('do not '+alias,'never '+alias,'not '+alias,"don't "+alias,alias+' please','please '+alias,'I said '+alias,alias+' now'):
                with self.subTest(text=text),self.assertRaises(ValueError):p.parse(text)
    def test_compounds_conflicts_and_contradictions_rejected(self):
        p=Parser()
        for a in p.commands:
            for b in p.commands:
                for text in (a+' and '+b,a+' then '+b,a+' or '+b,a+'. '+b):
                    with self.assertRaises(ValueError):p.parse(text)
    def test_recognition_errors_remain_rejected_no_fuzzy_repair(self):
        p=Parser()
        for text in ('Byward.','Packwood.','to left.','to the left.','Turned right.','to love.','Rockwood.','to a droid.','all right','go backward','move forward','stop moving','backword','[BLANK_AUDIO]'):
            with self.assertRaises(ValueError):p.parse(text)
    def test_generator_remains_reproducible_source_of_truth(self):
        tree=ast.parse((ROOT/'scripts/generate_grammar.py').read_text())
        rows=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='rows' for t in n.targets))
        expected='# phrase\tintent\tcontinuous (1=true, 0=false)\tangle_deg (0=absent)\n'+''.join('\t'.join(map(str,r))+'\n' for r in sorted(rows))
        self.assertEqual((ROOT/'shared/grammar.tsv').read_text(),expected)

class AliasOwnerTests(unittest.TestCase):
    setUp=base.InteractiveTests.setUp
    speech=base.InteractiveTests.speech
    confirm=base.InteractiveTests.confirm
    def test_alias_repeat_does_not_extend_pending_or_confirm(self):
        self.speech('forward');deadline=self.app.session.deadline;pending=self.app.session.pending_id
        for text in ('go forward','go straight'):
            self.speech(text);self.assertEqual(self.app.session.deadline,deadline);self.assertEqual(self.app.session.pending_id,pending)
        self.assertFalse(self.calls);self.confirm();self.assertEqual(sum(k=='START' for k,t in self.calls),1)
    def test_conflicting_alias_cancels_without_replacement(self):
        self.speech('left');self.speech('right');self.assertIsNone(self.app.session.pending)
        self.confirm();self.assertFalse(self.calls)
    def test_incomplete_and_stale_aliases_cannot_create_authority(self):
        for text in ('go straight','go back','left','right','backwards'):
            self.sequence+=1;self.clock.advance(.5)
            self.app.recognition(dict(sequence=self.sequence,text=text,started=self.clock()-.4,ended=self.clock()-.1,complete=False,end_reason='cap'))
            self.assertIsNone(self.app.session.pending);self.assertFalse(self.calls)
            self.sequence+=1
            self.app.recognition(dict(sequence=self.sequence,text=text,started=self.app.barrier-.2,ended=self.app.barrier-.1,complete=True))
            self.assertIsNone(self.app.session.pending);self.assertFalse(self.calls)
    def test_STOP_priority_revokes_alias_pending_no_confirmation(self):
        self.speech('go back');old=self.app.session.pending_id;self.w.signals.stop();self.app.poll()
        self.assertIsNone(self.app.session.pending);self.app.key(f'/confirm {old}',self.clock())
        self.assertNotIn('START',[k for k,t in self.calls]);self.assertIn('STOP',[k for k,t in self.calls])

if __name__=='__main__':unittest.main(verbosity=2)
