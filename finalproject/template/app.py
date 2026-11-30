# Final Project - Cartoonizer Web App
#
# What this file does:
#   A Flask web app that turns an uploaded photo into a cartoon using OpenCV.
#   The user uploads an image, sets three numbers (outline thickness, color
#   smoothing, number of colors) and the page shows the original and the cartoon.
#
# How the cartoon effect works:
#   1. Outlines: grayscale + median blur + adaptive threshold -> black lines
#   2. Colors:   k-means color reduction + bilateral filter -> flat colors
#   3. Combine:  bitwise AND puts the black lines on top of the colors
#
# Error handling:
#   - Files that are not images show a friendly message instead of crashing
#   - Uploads over 10 MB are rejected with a message (HTTP 413)
#   - Large photos are shrunk to 1000 px on the longest side, so the app stays
#     fast and within Render's 512 MB RAM limit
#   - Setting values are kept inside safe ranges
#
# Based on the class edge-detection template.
#
# to build:   docker build -t app .      
# to run:     docker run -p 80:80 app
# in browser: http://localhost

from flask import Flask, request, send_file, render_template_string, send_from_directory
import base64
import os
import cv2
import socket
import numpy as np

app = Flask(__name__)

hostname = socket.gethostname()

UPLOAD_FOLDER = "static"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ORIGINAL_PATH = os.path.join(UPLOAD_FOLDER, "original.png")

# Error handling / memory protection for Render's free plan (512 MB RAM)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # reject uploads over 10 MB
MAX_SIDE = 1000  # longest side of the image, in pixels, after resizing

# Default setting values (used when the page first loads)
DEFAULT_LINE = 9      # outline thickness (adaptive threshold block size)
DEFAULT_SMOOTH = 2    # how many times to run the bilateral filter
DEFAULT_COLORS = 8    # number of colors in the final cartoon

PAGE = """
<h2>Cartoonizer</h2>
<p><i>host={{ hostname }}</i></p>

<form method="POST" action="/" enctype="multipart/form-data">
    <label>Image:</label>
    <input type="file" name="image">

    <label>Outline Thickness:</label> 
    <input type="number" name="line" value="{{ line }}">

    <label>Color Smoothing:</label> 
    <input type="number" name="smooth" value="{{ smooth }}">        

    <label>Number of colors:</label>
    <input type="number" name="colors" value="{{ colors }}">

    <input type="submit" value="Run">
</form>

<hr>

{% if error %}<p>{{ error }}</p>{% endif %}


{% if original and cartoon %}

<h3>Result (Outline: {{ line }}, Smoothing: {{ smooth }}, Colors: {{ colors }})</h3>

<div style="display:flex; gap:20px; align-items:flex-start;">

    <div>
        <p><b>Original</b></p>
        <img src="data:image/png;base64,{{ original }}" style="max-width:350px;">
    </div>

    <div>
        <p><b>Cartoon</b></p>
        <img src="data:image/png;base64,{{ cartoon }}" style="max-width:350px;">
    </div>

</div>

{% endif %}
"""
def resize_if_large(img):
    """Shrink the image so its longest side is at most MAX_SIDE pixels.

    Phone photos (e.g. 4000x3000) use a lot of memory and make the bilateral
    filter very slow, so we scale them down before processing.
    """
    height, width = img.shape[:2]
    longest = max(height, width)

    # Already small enough - return it unchanged
    if longest <= MAX_SIDE:
        return img

    # Scale both sides by the same factor to keep the aspect ratio
    scale = MAX_SIDE / longest
    new_size = (int(width * scale), int(height * scale))
    # INTER_AREA is the recommended interpolation for shrinking images
    return cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)


def make_outlines(img, line_size):
    """Step 1: create bold black outlines (black lines on a white background).

    line_size must be an odd number; bigger values give thicker lines.
    """
    # Edges are found on brightness only, so convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Median blur removes small noise/texture so we don't get tiny speckled lines
    gray = cv2.medianBlur(gray, 7)

    # Adaptive threshold compares each pixel with its neighborhood
    # (line_size x line_size). Pixels darker than their surroundings become
    # black (edges), everything else becomes white.
    edges = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_MEAN_C,
        cv2.THRESH_BINARY,
        line_size,  # neighborhood size (must be odd)
        7,          # constant subtracted from the mean - higher = fewer lines
    )
    return edges

def reduce_colors(img, num_colors):
    """Reduce the image to num_colors colors using k-means clustering.

    k-means groups similar pixel colors together and replaces each pixel with
    the average color of its group, which gives flat, cartoon-like color areas.
    """
    # Reshape the image into a long list of pixels (one row per pixel, 3 columns BGR)
    pixels = np.float32(img).reshape(-1, 3)

    # Stop after 20 iterations or when the centers move less than 1.0
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)

    # Run k-means: labels = which group each pixel is in,
    # centers = the average color of each group
    _, labels, centers = cv2.kmeans(
        pixels, num_colors, None, criteria, 3, cv2.KMEANS_PP_CENTERS
    )

    # Replace every pixel with its group's color and reshape back to an image
    centers = np.uint8(centers)
    result = centers[labels.flatten()]
    return result.reshape(img.shape)

def smooth_colors(img, smooth_passes, num_colors):
    """Step 2: make the colors flat and smooth like a cartoon."""
    # Reduce colors first so the bilateral filter has flat areas to smooth
    color = reduce_colors(img, num_colors)

    # Bilateral filter blurs similar colors together but keeps edges sharp.
    # Running it several times makes the effect stronger.
    for _ in range(smooth_passes):
        color = cv2.bilateralFilter(color, d=9, sigmaColor=200, sigmaSpace=200)
    return color


def cartoonize(img, line_size=DEFAULT_LINE, smooth_passes=DEFAULT_SMOOTH,
               num_colors=DEFAULT_COLORS):
    """Turn a BGR image into a cartoon. Combines steps 1, 2 and 3."""
    # Step 1: black outlines
    edges = make_outlines(img, line_size)

    # Step 2: flat colors
    color = smooth_colors(img, smooth_passes, num_colors)

    # Step 3: combine. The mask keeps color only where edges is white,
    # so the black outline pixels stay black.
    cartoon = cv2.bitwise_and(color, color, mask=edges)
    return img, cartoon

def to_base64_png(img):
    """Encode an OpenCV image as a base64 PNG string so it can go into the HTML."""
    ok, buffer = cv2.imencode(".png", img)
    if not ok:
        raise ValueError("Could not encode image")
    return base64.b64encode(buffer).decode("utf-8")


def read_setting(name, default, low, high):
    """Read a number from the form and keep it inside a safe range.

    If the box is empty or not a number, the default is used instead.
    """
    try:
        value = int(request.form.get(name, default))
    except ValueError:
        value = default
    return max(low, min(high, value))

@app.route("/", methods=["GET", "POST"])
def index():
    """Root route: show the upload form (GET) or process an upload (POST)."""
    # --- Read the settings (or use defaults on the first visit) ---
    line = read_setting("line", DEFAULT_LINE, 3, 21)
    if line % 2 == 0:  # adaptive threshold needs an odd block size
        line += 1
    smooth = read_setting("smooth", DEFAULT_SMOOTH, 1, 5)
    colors = read_setting("colors", DEFAULT_COLORS, 2, 16)
    settings = dict(line=line, smooth=smooth, colors=colors)

    # --- First visit: just show the empty form ---
    if request.method == "GET":
        return render_template_string(PAGE, hostname=hostname, **settings)

    file = request.files.get("image")

    if file is not None and file.filename != "":
        # --- New upload: decode the bytes into an OpenCV image ---
        data = np.frombuffer(file.read(), np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)

        # Error handling: imdecode returns None if the file is not an image
        if img is None:
            return render_template_string(
                PAGE, hostname=hostname,
                error="That file is not an image. Please upload a JPG or PNG.",
                **settings)

        # Shrink big photos, then save it so the next run can reuse it
        img = resize_if_large(img)
        cv2.imwrite(ORIGINAL_PATH, img)
    elif os.path.exists(ORIGINAL_PATH):
        # --- No new file: reuse the last uploaded image with the new settings ---
        img = cv2.imread(ORIGINAL_PATH)
    else:
        # --- Nothing uploaded yet ---
        return render_template_string(PAGE, hostname=hostname, error="Please choose an image.", **settings)

    # --- Make the cartoon and send both images back to the page ---
    original, cartoon = cartoonize(img, line, smooth, colors)
    return render_template_string(
        PAGE, hostname=hostname,
        original=to_base64_png(original),
        cartoon=to_base64_png(cartoon),
        **settings,
    )


@app.errorhandler(413)
def too_large(_error):
    """Error handling: shown when the upload is bigger than MAX_CONTENT_LENGTH."""
    return render_template_string(
        PAGE, hostname=hostname,
        error="That file is too large (max 10 MB). Please upload a smaller image.",
        line=DEFAULT_LINE, smooth=DEFAULT_SMOOTH, colors=DEFAULT_COLORS), 413


if __name__ == "__main__":
    # Render sets the PORT environment variable; locally we default to port 80
    port = int(os.environ.get("PORT", 80))
    app.run(host="0.0.0.0", port=port)