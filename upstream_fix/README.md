# Upstream fix: memory records rendered as Python dicts

Patch against `openminion/openminion` `dev` at `da84176`.

```bash
git clone --branch dev https://github.com/openminion/openminion.git
cd openminion
git apply /path/to/memory-prompt-rendering.patch
pip install -e . pytest
pytest tests/memory/surfacing
```

Details and reproduction: [`../docs/BUG_REPORTS.md`](../docs/BUG_REPORTS.md).
