import csv
import time
import traceback
import requests
import os
from io import BytesIO
from PIL import Image
import pytesseract
from selenium import webdriver
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from PIL import Image, ImageOps, ImageEnhance

class RGPVScraper:
    def __init__(self, driver_path=None, tesseract_path=None):
        # Set default paths if not provided
        self.driver_path = driver_path or r"C:\edgedriver_win64\msedgedriver.exe"
        
        # Smart Tesseract Detection
        possible_tesseract_paths = [
            tesseract_path,
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
            os.path.expanduser(r"~\AppData\Local\Tesseract-OCR\tesseract.exe"),
        ]
        
        found_tesseract = False
        for path in possible_tesseract_paths:
            if path and os.path.exists(path):
                self.tesseract_path = path
                found_tesseract = True
                break
        
        if not found_tesseract:
            # Fallback to 'tesseract' command in PATH
            self.tesseract_path = "tesseract"
        
        # Configure Tesseract
        pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
        
        self.driver = None

    def start_driver(self):
        """Initializes the Edge WebDriver."""
        edge_options = Options()
        edge_options.add_argument("--headless")  # Optional: Run in headless mode for server
        edge_options.add_argument("--disable-gpu")
        edge_options.add_argument("--no-sandbox")
        
        # Check if driver exists
        if not os.path.exists(self.driver_path):
             # Try simple initialization without path (assumes in PATH)
             self.driver = webdriver.Edge(options=edge_options)
        else:
            service = EdgeService(self.driver_path)
            self.driver = webdriver.Edge(service=service, options=edge_options)

    def close_driver(self):
        """Closes the browser."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def process_students(self, roll_numbers, semester, output_csv_path):
        """
        Generator that yields status updates while processing students.
        Yields dicts like: {"type": "log", "message": "...", "progress": 50}
        """
        total_students = len(roll_numbers)
        processed_count = 0
        
        # Initialize CSV
        with open(output_csv_path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Roll No", "Name", "Result Status", "SGPA", "CGPA"])

        try:
            self.start_driver()
            
            for index, roll_number in enumerate(roll_numbers):
                processed_count = index + 1
                progress_percent = int((processed_count / total_students) * 100)
                
                yield {
                    "type": "log", 
                    "message": f"Processing roll number: {roll_number}",
                    "progress": progress_percent
                }

                try:
                    # Logic extracted from original script
                    url = "http://result.rgpv.ac.in/Result/ProgramSelect.aspx"
                    self.driver.get(url)

                    # Page 1
                    try:
                        radio_button = WebDriverWait(self.driver, 5).until(
                             EC.presence_of_element_located((By.ID, 'radlstProgram_1'))
                        )
                        radio_button.click()
                    except:
                        # Sometimes it might already be on the next page or load differently
                        pass

                    WebDriverWait(self.driver, 10).until(EC.url_changes(url))

                    # Page 2
                    text_input = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.ID, 'ctl00_ContentPlaceHolder1_txtrollno'))
                    )
                    text_input.clear()
                    text_input.send_keys(roll_number)

                    dropdown = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_drpSemester')
                    select = Select(dropdown)
                    select.select_by_value(str(semester))

                    # Wait for AutoPostBack (RGPV is slow, wait 5s to be safe)
                    time.sleep(5)

                    text_input.clear()
                    text_input.send_keys(roll_number)

                    dropdown = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_drpSemester')
                    select = Select(dropdown)
                    select.select_by_value(str(semester))

                    # === CAPTCHA RETRY LOOP ===
                    max_retries = 3
                    success = False
                    
                    for attempt in range(max_retries):
                        try:
                            # CAPTCHA
                            captcha_div = WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.ID, 'ctl00_ContentPlaceHolder1_pnlCaptcha'))
                            )
                            captcha_img = captcha_div.find_element(By.TAG_NAME, 'img')
                            captcha_src = captcha_img.get_attribute("src")
                            
                            if captcha_src.startswith("/"):
                                base_url = self.driver.current_url.split("/Result")[0]
                                captcha_src = base_url + captcha_src

                            yield {"type": "log", "message": f"Solving CAPTCHA (Attempt {attempt+1}/{max_retries})..."}
                            
                            # METHOD: Screenshot the element directly (Best for ASP.NET sites)
                            captcha_png = captcha_img.screenshot_as_png
                            captcha_image_pil = Image.open(BytesIO(captcha_png))
                            
                            # === Preprocessing ===
                            # Resize to make text clearer
                            captcha_image_pil = captcha_image_pil.resize((captcha_image_pil.width * 2, captcha_image_pil.height * 2), Image.BICUBIC)
                            # Grayscale
                            captcha_image_pil = captcha_image_pil.convert('L')
                            # Autocontrast
                            captcha_image_pil = ImageOps.autocontrast(captcha_image_pil)
                            
                            # Save debug image
                            debug_filename = f"captcha_debug_{roll_number}_{attempt}.png"
                            debug_path = os.path.join("results", debug_filename)
                            captcha_image_pil.save(debug_path)

                            # OCR Config: PSM 7, Whitelist A-Z0-9 (Assume Uppercase Preference)
                            custom_config = r'--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
                            captcha_answer = pytesseract.image_to_string(captcha_image_pil, config=custom_config).strip().upper()
                            
                            # Clean known bad chars
                            for ch in [" ", ".", ",", ";", "'", "\"", "-", "_"]:
                                captcha_answer = captcha_answer.replace(ch, "")

                            yield {"type": "log", "message": f"CAPTCHA found: {captcha_answer} (Saved to {debug_filename})"}

                            if not captcha_answer:
                                yield {"type": "log", "message": "OCR returned empty string, retrying..."}
                                continue

                            # Submit
                            captcha_input = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_TextBox1')
                            captcha_input.clear()
                            captcha_input.send_keys(captcha_answer + Keys.ENTER)

                            # Wait for result or alert
                            time.sleep(2) 
                            
                            # CASE 1: ALERT (Wrong Captcha)
                            try:
                                alert = WebDriverWait(self.driver, 3).until(EC.alert_is_present())
                                alert_text = alert.text
                                alert.accept()
                                yield {"type": "log", "message": f"Wrong CAPTCHA (Alert: {alert_text}). Retrying..."}
                                continue # Retry loop
                            except:
                                pass # No alert, check for result

                            # CASE 2: RESULT FOUND
                            try:
                                name_elem = WebDriverWait(self.driver, 5).until(
                                    EC.presence_of_element_located((By.ID, 'ctl00_ContentPlaceHolder1_lblNameGrading'))
                                )
                                # Scrape Data
                                name = name_elem.text.strip()
                                roll_elem = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_lblRollNoGrading')
                                result_status_elem = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_lblResultNewGrading')
                                sgpa_elem = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_lblSGPA')
                                cgpa_elem = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_lblcgpa')

                                data = [
                                    roll_elem.text.strip(),
                                    name,
                                    result_status_elem.text.strip(),
                                    sgpa_elem.text.strip(),
                                    cgpa_elem.text.strip()
                                ]
                                
                                # Write to CSV
                                with open(output_csv_path, mode='a', newline='', encoding='utf-8') as f:
                                    writer = csv.writer(f)
                                    writer.writerow(data)

                                yield {"type": "success", "message": f"Result found for {name}"}
                                success = True
                                break # Exit retry loop

                            except Exception as ex:
                                # Not an alert, not a result. Maybe page didn't load?
                                # Check if we are still on the same page
                                yield {"type": "error", "message": f"Element not found. Page source dump saved."}
                                # We can cycle to next attempt or just break
                                break 
                        
                        except Exception as e:
                             yield {"type": "error", "message": f"Attempt {attempt+1} error: {str(e)}"}
                             time.sleep(1)

                    if not success:
                        yield {"type": "error", "message": f"Failed to fetch result for {roll_number} after {max_retries} attempts."}

                    # Go back for next student (if not already there)
                    try:
                         # Click reset or reload page
                         reset_btn = self.driver.find_element(By.ID, 'ctl00_ContentPlaceHolder1_btnReset')
                         reset_btn.click()
                    except:
                         self.driver.get(url)  # Fallback: Reload page

                except Exception as e:
                    yield {"type": "error", "message": f"Error for {roll_number}: {str(e)}"}
                    continue
        
        except Exception as e:
            yield {"type": "error", "message": f"Fatal Driver Error: {str(e)}"}
        
        finally:
            self.close_driver()
            yield {"type": "complete", "message": "Process Completed"}
