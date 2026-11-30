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
The app is a Flask web page in `template/app.py`, built and run with Docker using the template's instructions (`docker build -t app .` and `docker run -p 80:80 app`), so it can also be deployed to Render. The page keeps the template's layout: the user uploads a photo, sets three numbers, clicks Run, and sees the original and the cartoon side by side. The page also shows the host name like the template.
 
The cartoon effect has three steps:
1. **Outlines** (`make_outlines`): grayscale, median blur, then adaptive thresholding to make bold black lines.
2. **Colors** (`smooth_colors` and `reduce_colors`): k-means clustering reduces the image to a few flat colors, then a bilateral filter smooths them while keeping edges sharp.
3. **Combine** (`cartoonize`): a bitwise AND puts the black outlines on top of the colors.
The three settings are **Outline thickness** (3–21, must be odd), **Color smoothing** (1–5 bilateral filter passes) and **Number of colors** (2–16). The last uploaded photo is saved in the `static` folder, so the user can change the settings and click Run again without re-uploading.
 
Changes from my design:
- I added k-means color reduction, because the bilateral filter alone did not make the colors flat enough to look like a cartoon.
- I used number boxes instead of sliders to keep the page the same as the template. Improving the styling and moving the HTML into a separate `templates/index.html` file is a future step.
Error handling:
- If the uploaded file is not an image, the page shows "That file is not an image" instead of crashing.
- Uploads larger than 10 MB are rejected with a message.
- Large photos are shrunk to 1000 pixels on the longest side, so the app stays fast and within Render's 512 MB RAM limit.
- Settings that are empty, not numbers or out of range are corrected automatically (for example, an even outline thickness is changed to the next odd number).
- Clicking Run before uploading anything shows "Please choose an image."
### AI usage during implementation
I used Claude (Anthropic) to help write `app.py`. I asked it to turn my design into working code that fits the class template, to add the three cartoon settings, and to add error handling and resizing for Render's memory limit. Claude also helped me write the comments explaining each function. When I ran into errors, I asked Claude to help debug them: a `NameError` because my HTML variable was called `HTML` in one place and `PAGE` in another, a "Not Found" page caused by an old Docker container still running on port 80, and an upload that didn't work because the form field name (`file`) didn't match the name the code read (`image`). I read through each function to understand how the outlines, color reduction and combining steps work, and tested the app myself in Docker.
 
## Test
I tested the app locally in Docker (`docker build -t app .`, `docker run -p 80:80 app`, http://localhost).
 
| # | Test | Expected result | Result |
|---|------|-----------------|--------|
| 1 | Open http://localhost | Form and host name appear | Pass |
| 2 | Click Run before uploading any image | "Please choose an image." message | Pass |
| 3 | Upload smiley.jpg with default settings (9, 2, 8) | Original and cartoon shown side by side | Pass |
| 4 | Change Number of colors to 3 and click Run without choosing a file | Same photo re-processed with only 3 colors | Pass |
| 5 | Change Outline thickness to 21 | Thicker, bolder black outlines | Pass |
| 6 | Enter an even Outline thickness (10) | App uses 11 instead and still works | Pass |
| 7 | Enter Number of colors = 99 and Color smoothing = abc | App uses 16 colors and the default smoothing (2) | Pass |
| 8 | Upload a large phone photo (4000 x 3000) | Photo is shrunk to 1000 px wide and the cartoon appears in about a second | Pass |
| 9 | Upload a file that is not an image (.txt) | "That file is not an image" message, no crash | Pass |
| 10 | Upload a file larger than 10 MB | "That file is too large (max 10 MB)" message | Pass |
 
Known limitations:
- Photos with a lot of fine texture (grass, hair) can get many small black lines; a higher outline thickness or fewer colors looks better for those.
- The page styling is still the basic template layout.
 