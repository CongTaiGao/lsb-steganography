"""Chạy demo: python python/app.py"""
import json

from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError

from benchmark import compare
from image_io import read_png_threshold
from sobel import AUTO_THRESHOLDS, DEFAULT_THRESHOLD, MAX_THRESHOLD, MIN_THRESHOLD, parse_threshold
from web_ops import decode, encode, read_upload

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=40 * 1024 * 1024, MAX_FORM_MEMORY_SIZE=2 * 1024 * 1024)
THRESHOLD_ERROR = f"Ngưỡng Sobel phải là số nguyên từ {MIN_THRESHOLD} đến {MAX_THRESHOLD}."


@app.get("/")
def index():
    return render_template("index.html", default_threshold=DEFAULT_THRESHOLD,
                           min_threshold=MIN_THRESHOLD, max_threshold=MAX_THRESHOLD,
                           auto_threshold_count=len(AUTO_THRESHOLDS))


@app.post("/api/encode")
@app.post("/api/compare", endpoint="compare_image")
def encode_image():
    value = request.form.get("threshold", DEFAULT_THRESHOLD)
    auto = value == "auto" and request.endpoint == "encode_image"
    threshold = parse_threshold(value)
    if threshold is None and not auto:
        return jsonify(error=THRESHOLD_ERROR), 400
    cover, error = read_upload(request.files.get("image"), resize=True)
    if error:
        return jsonify(error=error), 400
    text = request.form.get("text", "")
    if not text:
        return jsonify(error="Hãy nhập nội dung cần giấu."), 400
    if request.endpoint == "compare_image":
        size = request.form.get("size", type=int)
        if "size" in request.form and (size is None or not 1 <= size <= 1_000_000):
            return jsonify(error="Mức dữ liệu nhúng không hợp lệ."), 400
        return jsonify(compare(cover, text.encode("utf-8"), threshold, selected_size=size))
    result, error = encode(cover, text, threshold)
    return (jsonify(error=error), 400) if error else jsonify(result)


@app.post("/api/decode")
def decode_image():
    image_file = request.files.get("image")
    img, error = read_upload(image_file)
    if error:
        return jsonify(error=error), 400
    threshold = parse_threshold(request.form.get("threshold"))
    if "threshold" in request.form and threshold is None:
        return jsonify(error=THRESHOLD_ERROR), 400
    cover, expected = None, None
    if request.files.get("cover"):
        cover, error = read_upload(request.files["cover"])
        if error:
            return jsonify(error=error), 400
    if request.files.get("meta"):
        meta = json.load(request.files["meta"])
        if not isinstance(meta, dict):
            return jsonify(error="Metadata cần là một đối tượng JSON."), 400
        if meta.get("method", "adaptive") != "adaptive":
            return jsonify(error="Tệp JSON phải dùng phương pháp LSB Sobel adaptive."), 400
        meta_threshold = parse_threshold(meta.get("threshold"))
        if "threshold" in meta and meta_threshold is None:
            return jsonify(error=THRESHOLD_ERROR), 400
        if threshold is None:
            threshold = meta_threshold
        message = meta.get("message")
        if message is not None and not isinstance(message, str):
            return jsonify(error="Thông điệp trong metadata cần là văn bản."), 400
        if message is not None:
            expected = message.encode("utf-8")
    if "expected" in request.form:
        expected = request.form["expected"].encode("utf-8")
    if threshold is None:
        threshold = parse_threshold(read_png_threshold(image_file.stream)) or DEFAULT_THRESHOLD
    result, error = decode(img, cover, expected, threshold=threshold)
    return (jsonify(error=error), 400) if error else jsonify(result)


@app.errorhandler(413)
def too_large(error):
    return jsonify(error="Tổng dữ liệu tải lên vượt 40 MB."), 413


@app.errorhandler(UnidentifiedImageError)
@app.errorhandler(Image.DecompressionBombError)
@app.errorhandler(OSError)
@app.errorhandler(ValueError)
@app.errorhandler(TypeError)
def bad_input(error):
    return jsonify(error="Không đọc được ảnh hoặc JSON. Hãy kiểm tra lại tệp đầu vào."), 400


@app.after_request
def no_cache(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
