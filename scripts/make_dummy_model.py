"""Write a tiny ONNX model that returns fixed boxes. Used by CI to smoke-test the freshly built image."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "tests"))
from helpers import make_dummy_onnx  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "models")
    out.mkdir(exist_ok=True)
    make_dummy_onnx(out / "best.onnx", [(320, 320, 100, 200, 0.9), (100, 300, 60, 180, 0.8)])
    (out / "metadata.json").write_text(
        '{"name":"dummy","architecture":"dummy","input_size":640,"classes":["book"],"metrics":{},"latency":{}}'
    )
    print("dummy model written to", out)
