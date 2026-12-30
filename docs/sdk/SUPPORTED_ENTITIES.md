# Registered text recognizers

The [shared factory](../../src/sandiraksa/detection/shared_scan.py) registers eight recognizers for 13 policy entity identifiers. Use the left column for required_recognizers and the middle column for enabled_entity_types.

| Registry name | Entity | Detection boundary |
| --- | --- | --- |
| regex | EMAIL_ADDRESS, PHONE_NUMBER | Common email and international or grouped phone forms |
| regex | CREDIT_CARD, IBAN_CODE | Numeric and account patterns without guaranteed checksum validation |
| regex | IP_ADDRESS, URL | IPv4, limited IPv6, HTTP(S) and www forms |
| nik | ID_NIK | Indonesian national identity number |
| npwp | ID_NPWP | Tax identifier formats |
| kk | ID_KK | Family card number |
| id_phone | ID_PHONE | Indonesian phone formats |
| bpjs | ID_BPJS | Legacy BPJS membership recognizer |
| date_of_birth | DATE_OF_BIRTH | Birth date context |
| id_person | PERSON | Indonesian name cues |

The structured set excludes the last two rows. Both SDK factories enable the full set. Numeric formats can overlap. A match does not authenticate an identifier. Passport, SIM, enhanced recognizers and optional NER modules are outside this registration list.

[Person detection](../../src/sandiraksa/detection/recognizers/id_person.py) uses name labels, EMR structure, JSON keys and narrative cues. A name label scores 0.9 and a free-text cue 0.8. Unlabelled names, unfamiliar layouts and spelling variants can escape. Nearby ordinary words can be mistaken for names. These scores are rule settings, unrelated to [measured accuracy](../architecture/BENCHMARKS.md).

## Local extensions

[Custom patterns](../../src/sandiraksa/detection/custom_patterns.py) come from the application configuration file custom_patterns.json. Supported modes are regex, word, contains and exact. Enabled matches enter the SDK separately at 0.95. Labels can fall back to a generic redaction marker. They do not extend the built-in policy enumeration.

A site can test a local medical record format with synthetic positives and negatives. BPJS, EMR cues and replacement labels such as MEDICAL_RECORD do not provide general diagnosis, medication or PHI coverage. Review pattern cost and false matches before use.
