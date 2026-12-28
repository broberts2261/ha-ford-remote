# Bringing in upstream releases

- `python3 tools/upstream.py status` shows whether marq24/ha-fordpass has a newer release.
- `python3 tools/upstream.py risk TAG` lists lines to review before merging.
- `python3 tools/upstream.py merge TAG` merges a release into the working tree. It never commits.
- `python3 tools/check_behavior.py` checks that Ford Remote's own fixes still work, using simulated Ford replies.

`UPSTREAM_VERSION` holds the last merged release.
