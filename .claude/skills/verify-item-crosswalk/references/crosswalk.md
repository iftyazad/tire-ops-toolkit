# Crosswalk input and output

Both files are UTF-8 CSVs. The master has an `item_id` column. The inbound file
has a `line_id` column. Each also has these comparison fields:

| Field | Fictional example |
| --- | --- |
| `brand` | Sample Tread |
| `model` | Trail Road |
| `size` | 215/55R17 |
| `load_index` | 94 |
| `speed_rating` | V |
| `load_range` | XL |
| `service_type` | Passenger |
| `sidewall` | Black |

IDs retain leading zeros and case. Comparison fields ignore case and repeated
whitespace. Size ignores whitespace but preserves all punctuation. A verified
size alias or equivalent marking belongs in the source mapping. Leave uncertain
specs blank in the inbound file. Missing specs on a master row are input errors
because that master cannot support an exact comparison.

| Status | Result |
| --- | --- |
| `MATCHED` | A single exact variant and its master ID |
| `AMBIGUOUS` | More than one exact master ID |
| `MISSING_SPEC` | An incomplete inbound spec |
| `NO_EXACT_MATCH` | No exact variant, with up to eight nearby candidates if available |

Nearby candidates share the stated brand, model and size. Their differing
fields are for manual review. JSON results follow inbound order and include
the CSV record numbers. Exit 0 means every inbound line matched, exit 1 means
some lines need review, and exit 2 means an input could not be processed.
