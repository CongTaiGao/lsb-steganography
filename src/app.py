"""Chạy demo: python python/app.py"""
import json

from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError

from web_ops import decode, encode, read_upload

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=40 * 1024 * 1024, MAX_FORM_MEMORY_SIZE=2 * 1024 * 1024)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/encode")
def encode_image():
    cover, error = read_upload(request.files.get("image"), resize=True)
    if error:
        return jsonify(error=error), 400
    text = request.form.get("text", "")
    if not text:
        return jsonify(error="Hãy nhập nội dung cần giấu."), 400
    result, error = encode(cover, text)
    return (jsonify(error=error), 400) if error else jsonify(result)


@app.post("/api/decode")
def decode_image():
    img, error = read_upload(request.files.get("image"))
    if error:
        return jsonify(error=error), 400
    cover, expected = None, None
    if request.files.get("cover"):
        cover, error = read_upload(request.files["cover"])
        if error:
            return jsonify(error=error), 400
    if request.files.get("meta"):
        meta = json.load(request.files["meta"])
        if not isinstance(meta, dict):
            return jsonify(error="Metadata cần là một đối tượng JSON."), 400
        if meta.get("method", "adaptive") != "adaptive" or float(meta.get("threshold", 64)) != 64:
            return jsonify(error="Metadata không khớp cấu hình Sobel LSB (T = 64)."), 400
        message = meta.get("message")
        if message is not None and not isinstance(message, str):
            return jsonify(error="Thông điệp trong metadata cần là văn bản."), 400
        if message is not None:
            expected = message.encode("utf-8")
    if "expected" in request.form:
        expected = request.form["expected"].encode("utf-8")
    result, error = decode(img, cover, expected)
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
