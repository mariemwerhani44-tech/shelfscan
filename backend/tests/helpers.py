"""Build a tiny real ONNX model that returns fixed YOLO-style detections (shape 1 x (4+nc) x N)."""

import numpy as np
import onnx
from onnx import TensorProto, helper


def make_dummy_onnx(path, boxes):
    """boxes: list of (cx, cy, w, h, score) in 640x640 letterbox space, one class."""
    arr = np.array(boxes, dtype=np.float32).T[None]  # (1, 5, N)
    const = helper.make_tensor("c", TensorProto.FLOAT, arr.shape, arr.flatten().tolist())
    zero = helper.make_tensor("z", TensorProto.FLOAT, [1], [0.0])
    nodes = [
        helper.make_node("ReduceMean", ["images"], ["m"], keepdims=0),
        helper.make_node("Mul", ["m", "z"], ["mz"]),
        helper.make_node("Constant", [], ["cc"], value=const),
        helper.make_node("Add", ["cc", "mz"], ["output0"]),
    ]
    graph = helper.make_graph(
        nodes,
        "dummy",
        [helper.make_tensor_value_info("images", TensorProto.FLOAT, [1, 3, 640, 640])],
        [helper.make_tensor_value_info("output0", TensorProto.FLOAT, list(arr.shape))],
        initializer=[zero],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    onnx.save(model, str(path))
    return str(path)
