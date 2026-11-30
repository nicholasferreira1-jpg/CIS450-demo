# Final Project

## Description
My final project is a web application, deployed as a Docker image on Render, that turns photos into cartoons. The user uploads an image through the web page, and the app uses OpenCV to smooth the colors and outline the edges, then displays the cartoon version in the browser. It builds on the edge-detection template provided in class.

## Design
I am approaching this project by prototyping on top of the class template, which already has a working Flask web page, image upload, and Docker setup that runs on Render. 
My plan is to keep the template's upload-and-display flow and replace the edge-detection step with a cartoon effect. From my research, the common cartoonizer method has three steps: 
- convert the image to grayscale, blur it, and use adaptive thresholding to create bold black outlines;
- smooth the colors with a bilateral filter, which flattens colors while keeping edges sharp; 
- combine the outlines with the smoothed colors using a bitwise AND. 

I will first test this as a small Python script on the smiley image and a few photos, then move it into app.py. Later, I'd like to add sliders so the user can adjust outline thickness and color smoothing, similar to the threshold control in the template. One concern is Render's free-plan limit of 512 MB of RAM, because the bilateral filter is slow and memory-heavy on large photos, so I plan to resize large uploads before processing.

Websites I used to figure out how to code this:
- OpenCV Smoothing Images tutorial (bilateral filter): https://docs.opencv.org/4.x/d4/d13/tutorial_py_filtering.html
- OpenCV Image Thresholding tutorial (adaptive threshold): https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
- GeeksforGeeks, Cartooning an Image using OpenCV – Python: https://www.geeksforgeeks.org/cartooning-an-image-using-opencv-python/
- Cartoonify an Image with OpenCV in Python (DataFlair): https://data-flair.training/blogs/cartoonify-image-opencv-python/
- Render free plan limits: https://render.com/docs/free

AI usage: I used Claude (Anthropic) during this phase. I asked it to suggest project ideas that fit the template. I also asked how a cartoon effect is made in OpenCV, which led me to the bilateral filter and adaptive threshold approach above. 

## Implementation
The app is a Flask web page in `template/app.py`, built and run with Docker using the template's instructions (`docker build -t app .` and `docker run -p 80:80 app`), so it can also be deployed to Render. The user uploads a photo, sets three numbers, clicks Run, and sees the original and the cartoon side by side. The page also shows the host name like the template.

The cartoon effect has three steps:
1. **Outlines** (`make_outlines`): grayscale, median blur, then adaptive thresholding to make bold black lines.
2. **Colors** (`smooth_colors` and `reduce_colors`): k-means clustering reduces the image to a few flat colors, then a bilateral filter smooths them while keeping edges sharp.
3. **Combine** (`cartoonize`): a bitwise AND puts the black outlines on top of the colors.

The three settings are **Outline thickness** (3–21, must be odd), **Color smoothing** (1–5 bilateral filter passes) and **Number of colors** (2–16). The last uploaded photo is saved in the `static` folder, so the user can change the settings and click Run again without re-uploading.

Changes from my design:
- I added k-means color reduction, because the bilateral filter alone did not make the colors flat enough to look like a cartoon.
- I used number boxes instead of sliders.
- I moved the web page out of `app.py` into `templates/index.html` and added `static/style.css` for a comic-style look (thick black outlines, flat bright colors) that matches the cartoon effect.

Error handling:
- If the uploaded file is not an image, the page shows "That file is not an image" instead of crashing.
- Uploads larger than 10 MB are rejected with a message.
- Large photos are shrunk to 1000 pixels on the longest side, so the app stays fast and within Render's 512 MB RAM limit.
- Settings that are empty, not numbers or out of range are corrected automatically (for example, an even outline thickness is changed to the next odd number).
- Clicking Run before uploading anything shows "Please choose an image."

### AI usage during implementation
I used Claude (Anthropic) to help write `app.py`. I asked it to turn my design into working code that fits the class template, to add the three cartoon settings, and to add error handling and resizing for Render's memory limit. When I ran into errors, I asked Claude to help debug them: a `NameError` because my HTML variable was called `HTML` in one place and `PAGE` in another, a "Not Found" page caused by an old Docker container still running on port 80, and an upload that didn't work because the form field name (`file`) didn't match the name the code read (`image`). I read through each function to understand how the outlines, color reduction and combining steps work, and tested the app myself in Docker.

## Test
I tested the app locally in Docker (`docker build -t app .`, `docker run -p 80:80 app`, http://localhost). Screenshots of each test are in the `media` folder.

### Summary
| # | Feature tested | Expected result | Result |
|---|----------------|-----------------|--------|
| 1 | Page loads | Form and host name appear | Pass |
| 2 | Upload an image (smiley.jpg, default settings) | Original and cartoon shown side by side | Pass |
| 3 | Re-run with fewer colors, no new upload | Same image re-processed with 3 colors | Pass |
| 4 | Thicker outlines | Outline thickness 21 gives bolder lines | Pass |
| 5 | Even outline thickness | 10 is changed to 11 and still works | Pass |
| 6 | Out-of-range / empty settings | Colors 99 becomes 16, empty smoothing becomes 2 | Pass |
| 7 | Large phone photo | Photo is resized and the cartoon appears quickly | Pass |
| 8 | Run with no image uploaded | "Please choose an image." message | Pass |
| 9 | Upload a file that is not an image | "That file is not an image" message, no crash | Pass |
| 10 | Upload a file over 10 MB | "That file is too large (max 10 MB)" message | Pass |

### 1. Page loads
I opened http://localhost and the form appeared with the three settings and the host name.

![Page loads](media/01_page_loads.png)

### 2. Upload an image
I loaded image.jpg with the default settings (outline 9, smoothing 2, colors 8) and the original and cartoon images displayed side by side.

![Smiley cartoon](media/02_image_cartoon.png)

### 3. Re-run with fewer colors
I changed Number of colors to 3 and clicked Run without choosing a new file. The app reused the last image and the cartoon had only 3 flat colors.

![3 colors](media/03_three_colors.png)

### 4. Thicker outlines
I set Outline thickness to 21 and the black outlines became thicker and bolder.

![Outline 21](media/04_outline_21.png)

### 5. Even outline thickness
Adaptive threshold needs an odd number, so I entered 10. The app changed it to 11 (shown in the Result heading) and the cartoon still worked.

![Outline 10 becomes 11](media/05_outline_even.png)

### 6. Out-of-range and empty settings
I entered 99 for Number of colors and left Color smoothing empty. The app kept the values in range and used 16 colors and the default smoothing of 2, without crashing.

![Invalid settings](media/06_invalid_settings.png)
![Invalid settings](media/061_invalid_settings.png)

### 7. Large phone photo
I uploaded a large photo from my phone. The app shrank it to 1000 pixels on the longest side and the cartoon appeared quickly.

![Large photo](media/07_large_photo.png)

### 8. Run with no image
Before uploading anything, I clicked Run. The page showed "Please choose an image."

![No image](media/08_no_image.png)

### 9. File that is not an image
I tried to upload a .txt file. When files are open to choose a picture, it makes sure to only allow images to be submmited.

![Not an image](media/09_not_an_image.png)

### 10. File over 10 MB
I uploaded a file larger than 10 MB. The page showed "That file is too large (max 10 MB)."

![Too large](media/10_too_large.png)

### Known limitations
- Photos with a lot of fine texture (grass, hair) can get many small black lines; a higher outline thickness or fewer colors looks better for those.