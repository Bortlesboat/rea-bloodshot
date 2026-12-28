"""Read YAML labels for the native evaluator."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def labels(path):
    import yaml

    class LabelLoader(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            result = super().construct_mapping(node, deep)
            if len(result) != len(node.value) or any(type(key) is not str for key in result):
                raise ValueError("Use unique text keys in YAML labels")
            return result

    try:
        return yaml.load(Path(path).read_text(), Loader=LabelLoader)
    except yaml.YAMLError as exc:
        raise ValueError("Cannot read the YAML manifest") from exc


if __name__ == "__main__":
    try:
        value = labels(sys.argv[2])
        print(json.dumps(value, ensure_ascii=False, allow_nan=False))
    except (ImportError, KeyError, IndexError, TypeError, ValueError, OSError, RuntimeError) as exc:
        sys.exit(f"Cannot read labels or transcript. {exc}")
