"""Independently compare 41 consecutive PCM blocks to the upstream streaming graph."""
import argparse
import hashlib
from pathlib import Path
import re

import numpy as np
import onnxruntime as ort

MODEL = "b4718df6228e7bdf1a8a435cf98f838636eb2fd331acabf86ba87c5192ebcb87"


def fixture():
    state = 0x1729
    data = np.zeros((41, 256), np.float32)
    for sample in range(40 * 256):
        state = (1664525 * state + 1013904223) & 0xffffffff
        p = sample % 79
        triangle = p - 20 if p < 40 else 59 - p
        data.flat[sample] = (triangle * 16 + (state >> 24) - 128) / 1024
    return data


def read_hex(path):
    words = Path(path).read_text("ascii").splitlines()
    if len(words) != 41*256 or any(not re.fullmatch("[0-9a-fA-F]{8}", x) for x in words):
        raise ValueError("Expected exactly 10496 eight-digit words")
    values = np.array([int(s, 16) for s in words], dtype=np.uint32).view(np.float32)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite output")
    return values.reshape(41, 256)


def reference(model, blocks):
    if hashlib.sha256(model.read_bytes()).hexdigest() != MODEL:
        raise ValueError("Use the pinned gtcrn_simple.onnx file")
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = cfg.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model), sess_options=cfg, providers=["CPUExecutionProvider"])
    inputs = session.get_inputs()
    states = [np.zeros(x.shape, np.float32) for x in inputs[1:]]
    window = np.sin(np.arange(512)*np.pi/512)
    previous = tail = np.zeros(256)
    rows = []
    for current in blocks:
        ft = np.fft.rfft(window*np.concatenate((previous, current)))
        spec = np.column_stack((ft.real, ft.imag)).astype(np.float32).reshape(1, 257, 1, 2)
        result, *states = session.run(None, {x.name: v for x, v in zip(inputs, [spec, *states])})
        re, im = result.reshape(257, 2).astype(np.float64).T
        audio = np.fft.irfft(re+1j*im)*window
        rows.append(tail+audio[:256])
        previous, tail = current, audio[256:]
    return np.stack(rows)


def compare(actual, expected):
    diff = actual.astype(np.float64) - expected
    peak = float(abs(diff).max())
    rms = float(np.sqrt(np.mean(diff**2)))
    ratio = float(np.linalg.norm(diff)/np.linalg.norm(expected))
    if not (peak <= 1.e-5 and ratio <= 1.e-4):
        raise ValueError(f"Error above numeric limits: {peak=}, {ratio=}")
    return peak, rms, ratio


def main():
    p = argparse.ArgumentParser()
    p.add_argument('model', type=Path)
    p.add_argument('--output', default=Path(__file__).with_name('output.hex'), type=Path)
    p.add_argument('--input', type=Path)
    args = p.parse_args()
    data = fixture()
    if args.input:
        np.testing.assert_array_equal(data, read_hex(args.input))
    result = read_hex(args.output)
    expected = reference(args.model, data)
    peak, rms, ratio = compare(result, expected)
    print(f"41 hops, 10496 samples. Max absolute {peak:.9g}, RMS {rms:.9g}, relative L2 {ratio:.9g}")
    print("PASS")


if __name__ == '__main__':
    main()
