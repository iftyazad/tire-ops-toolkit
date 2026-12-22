---
name: verify-item-crosswalk
description: Match inbound tire lines to an authoritative item master using a complete variant signature. Use when supplier IDs differ, several products share a size, or a receiver needs a clean exception list.
---

# Verify an item crosswalk

1. Use the current item master and the inbound list for this shipment. Import identifiers as text. Preserve each inbound row, including repeated product variants on separate shipment lines.
2. Map brand, model, size, load index, speed rating, load range, service type and sidewall to the helper's columns. Treat unknown or unlisted attributes as missing. Document any verified alias mapping before conversion.
3. Run [the crosswalk helper](scripts/verify_crosswalk.py).

   ```sh
   python3 scripts/verify_crosswalk.py examples/master.csv examples/inbound.csv
   ```

4. Use the item ID only for a unique complete match. For other statuses, return the line with the reason and candidate differences. Check the original spec or request a reviewed mapping before resolving an exception.
5. Check that every inbound line has a result. Review any conversion from the source export, especially leading zeros, size punctuation, dual load indices and markings. Apply any approved mappings in the destination workflow.

See the [input contract](references/crosswalk.md) for normalization and status definitions.
