"""File-only admission for reviewed, mixed-method final HAND deployments.

The immutable record replaces neither original receipts nor their ABORT verdicts.
No esptool, serial, programmer, reset or flash operation is performed here.
"""
from pathlib import Path
import m10_rf5_deploy as d

R = d.R
REVIEW = R/'docs/testing/evidence/M10_HAND_FINAL/deployment_acceptance_20261221_01'
RECORD = REVIEW/'acceptance.json'
RECORD_SHA = '8b9bb029395a2bc6cdb1add3bab1fca97488697afb52ca029381b683b1c302d3'
SESSION = R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_vmoff_20261221_01'


def validate():
    d.need(d.sha(RECORD) == RECORD_SHA, 'Consolidated acceptance record changed; review required')
    record = d.load(RECORD)
    d.need(record['schema'] == 1 and record['mock_only'] is False and
           record['status'] == 'DEPLOYMENT_ACCEPTED_FROM_RETAINED_EVIDENCE', 'Invalid acceptance provenance')
    inventory = R/record['inventory_path']
    d.need(d.sha(inventory) == record['inventory_sha256'], 'Retained inventory changed')
    saved = d.load(inventory)
    actual = {str(q.relative_to(R)) for folder in record['source_roots']
              for q in (R/folder).rglob('*') if q.is_file()}
    d.need(actual == set(saved), 'Retained deployment evidence file set changed')
    for name, item in saved.items():
        q = R/name
        d.need(q.stat().st_size == item['bytes'] and d.sha(q) == item['sha256'],
               'Retained deployment evidence changed: '+name)
    d.need(d.sha(REVIEW/'reviewed_deployment_helper.py') == record['reviewed_helper_sha256'],
           'Frozen historical deployment helper changed')
    # Current checks still verify candidate, rollback, boot/partition and layout pins.
    import deploy_m10_hand_final as f
    manifest, images = f.checks()
    d.need(record['manifest_sha256'] == f.MANIFEST_SHA, 'Acceptance manifest mismatch')
    for role, items in images.items():
        a, b = items[0], record['boards'][role]
        d.need((b['bytes'], b['candidate_SHA256'], b['offset']) ==
               (a['bytes'], a['sha256'], a['offset']), 'Accepted candidate mismatch: '+role)
        d.need(b['full_byte_readback_PASS'] is (role != 'bridge') and
               b['SHA256_readback_PASS'] is (role != 'bridge'), 'Readback method misclassified')
    return manifest


def prepare_session(p, helper, mock_only=False):
    """Create only a new functional evidence area; never repin an old deployment."""
    validate()
    p = Path(p).resolve()
    d.need(p.is_relative_to(SESSION.parent) and p.name.startswith('hand_final_vmoff_'),
           'Use a separate hand_final_vmoff_ evidence directory; no historical repinning')
    if not p.exists():
        p.mkdir()
        d.save(p/'deployment_acceptance.json', dict(record=str(RECORD), sha256=RECORD_SHA,
                                                   helper_sha256=d.sha(helper), mock_only=mock_only))
    validate_session(p, helper, allow_mock=mock_only)


def validate_session(p, helper, allow_mock=False):
    m = validate()
    d.need(not (p/'ABORT.json').exists(), 'VM-OFF session ABORT; stop for review')
    pin = d.load(p/'deployment_acceptance.json')
    d.need(pin.get('mock_only') is False or (allow_mock and pin.get('mock_only') is True),
           'Mock/missing provenance cannot authorize hardware IO')
    d.need(pin == dict(record=str(RECORD), sha256=RECORD_SHA,
                       helper_sha256=d.sha(helper), mock_only=pin['mock_only']),
           'Functional workflow pin changed; review required')
    return m


if __name__ == '__main__':
    validate()
    print('OFFLINE ACCEPTANCE PASS — Hand/STM32 full byte/SHA256; Bridge approved ROM MD5 +393216 exact bytes. No device IO.')
