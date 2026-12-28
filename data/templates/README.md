# Reference data templates

* `reference_template.csv` - empty template with the required columns. Fill it only from official,
  citable sources. **This repository ships no regulatory entries.**
* `sample_nonregulatory_test_data.csv` - fabricated rows for software tests and UI demos. Every
  row is labeled `SAMPLE TEST DATA`; importing it must use the "sample" flag so reports mark it.

Required columns: category, classification, source, source_url, retrieval_date, jurisdiction,
evidence_quality, plus at least one of inchikey / cas / source_identifier / name.
Categories: carcinogenicity, mutagenicity, acute_toxicity, chronic_toxicity,
environmental_hazard, flammability_reactivity, regulatory. `aliases` is `|`-separated or a JSON list.
