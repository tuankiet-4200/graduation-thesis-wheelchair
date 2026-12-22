# Revised Bridge MD5 acceptance — proposal, not approved hardware PASS

Actual cachedexact393216B and originalwriteMD5PASS retained. LocalpinnedSHA9885…
andlocalMD5 7aa443c4158b568cdeb03ef360ccc419 checked. Actualnew deviceMD5 notrun.
No hardware/read/write/reset/firmwarebuild byCodex; allhistoricalsource files and
archives verified unchanged. Source05inventory captures23files.

6focused tests PASS in mock_tests_03.log (nativeROM/stub packet/range/forms,
explicitmethodapproval gating including Enter/EOF/wronginput and STMfullreadback).
Firstmocklog caught a module-versus-class constant lookup offline; corrected before
hardware. Allmocklogs retained; mockpayloads ignored narrowly, not actual evidence.

Current onecommand and explicitmethodapproval proposal:
../../../M10_HAND_FINAL_MD5_ACCEPTANCE_PROPOSAL_VI.md
Do not claim fullBridgebyte orSHA256readback; legacyfullreadback admission unchanged.
