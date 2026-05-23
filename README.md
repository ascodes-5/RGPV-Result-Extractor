b# RGPV Result Extractor Pro

A modern, automated web application to extract particular semester results from the RGPV University website using Selenium and OCR.

## 🚀 Features

-   **Modern Dashboard**: Clean, glassmorphic UI for easy interaction.
-   **Bulk Processing**: Upload a CSV of roll numbers to fetch results in batch.
-   **Automated CAPTCHA Solving**: Uses Tesseract OCR to bypass CAPTCHA.
-   **Real-time Feedback**: View live logs and progress percentage as the bot works.
-   **Data Export**: Automatically generates a downloadable CSV with SGPA/CGPA.

---

## 🛠️ Prerequisites

Before running the application, ensure you have the following installed:

1.  **Python 3.x**: [Download Python](https://www.python.org/downloads/)
2.  **Microsoft Edge**: The browser should be installed.
3.  **Edge WebDriver**:
    -   Download the driver matching your Edge version from [Microsoft Edge WebDriver](https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/).
    -   Place `msedgedriver.exe` in `C:\edgedriver_win64\` (or update the path in `scraper_engine.py`).
4.  **Tesseract OCR**:
    -   Download and install from [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki).
    -   Default path expected: `C:\Program Files\Tesseract-OCR\tesseract.exe`.

---

## 📦 Installation

1.  **Navigate to the project directory**:
    ```powershell
    cd "d:\Aditya\RGPV Results Extractor\Result-Scraper"
    ```

2.  **Install Python Dependencies**:
    ```powershell
    pip install -r requirements.txt
    ```

---

## ▶️ How to Run

1.  **Start the Web Server**:
    Run the following command in your terminal:
    ```powershell
    python app.py
    ```

2.  **Access the Dashboard**:
    Open your web browser and go to:
    👉 **http://127.0.0.1:5000**

3.  **Start Scraping**:
    -   Select the **Semester** from the dropdown.
    -   Upload your **CSV file** containing roll numbers (must have roll numbers in the first column).
    -   Click **Start Extraction**.

4.  **Download Results**:
    -   Watch the progress circle and logs.
    -   Once complete, a **"Download CSV"** button will appear. Click it to save your results.

---

## 📂 Project Structure

-   `app.py`: The Flask web server.
-   `scraper_engine.py`: The core logic for browser automation.
-   `templates/index.html`: The HTML frontend.
-   `static/style.css`: The styling.
-   `static/script.js`: Client-side logic.
-   `uploads/`: Temporary folder for uploaded CSVs.
-   `results/`: Folder where generated results are saved.
