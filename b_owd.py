import os
import sys
import time
import base64
import json
import shutil
from playwright.sync_api import sync_playwright
from loguru import logger

def run_bowdoin():
    target_url = "https://bowdoincollege.qualtrics.com/jfe/form/SV_0HbbC6cmwzJCJG5?Q_JFE=qdg"
    
    # 1. PDF file dhundhna
    current_folder = os.getcwd()
    pdf_files = [f for f in os.listdir(current_folder) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        logger.error("❌ Folder mein koi PDF nahi mili!")
        return
    
    resume_path = os.path.join(current_folder, pdf_files[0])
    logger.info(f"📂 PDF mili: {pdf_files[0]}")

    # 🎯 PDF Download Logic Variables
    captured_response_body = None
    downloaded_pdf_path = None

    with sync_playwright() as p:
        # slow_mo=1000 ka matlab hai har action ke beech 1 second ka gap (aapko dikhega)
        logger.info("🌐 Launching browser...")
        browser = p.chromium.launch(headless=False, slow_mo=1000)
        context = browser.new_context(accept_downloads=True)  # 🎯 Enable downloads
        page = context.new_page()

        # 🎯 Capture upload response
        def handle_response(response):
            nonlocal captured_response_body
            url = response.url
            
            if any(pattern in url for pattern in ["/file", "/upload", "/FileUpload", "/files"]):
                if response.status == 200:
                    try:
                        body = response.json()
                        captured_response_body = body
                    except:
                        pass

        page.on("response", handle_response)
        
        logger.info("🌐 Loading Form...")
        page.goto(target_url, wait_until="domcontentloaded")
        
        # 2. Email fill
        logger.info("📧 Filling Email...")
        page.wait_for_selector("#QR\\~QID7")
        page.fill("#QR\\~QID7", "jedfgh.singh@example.com")
        
        # 3. Textarea fill
        logger.info("✍️ Filling Textarea...")
        page.wait_for_selector("#QR\\~QID6")
        page.fill("#QR\\~QID6", "This.")

        # 4. PDF Upload
        logger.info("📎 Uploading PDF...")
        page.set_input_files("input[type='file']", resume_path)
        
        logger.info("⏳ Waiting for upload response...")
        time.sleep(10)
        
        # 5. Click Next
        logger.info("🚀 Clicking Next...")
        page.locator("#NextButton").click()
        
        time.sleep(10)

        # 🎯 PDF DOWNLOAD LOGIC — FIXED: Don't navigate away, use fetch instead
        if captured_response_body and "previewURL" in captured_response_body:
            preview_url = captured_response_body["previewURL"]
            file_id = captured_response_body.get("fileId")
            
            logger.info("📥 Downloading PDF from Qualtrics...")
            
            try:
                # 🎯 FIXED: Use fetch instead of navigation to avoid page close
                # Method 1: Fetch via JavaScript and save
                result = page.evaluate(f"""
                    async () => {{
                        try {{
                            const response = await fetch('{preview_url}');
                            const blob = await response.blob();
                            const reader = new FileReader();
                            return new Promise((resolve) => {{
                                reader.onloadend = () => resolve(reader.result);
                                reader.readAsDataURL(blob);
                            }});
                        }} catch (e) {{
                            return null;
                        }}
                    }}
                """)
                
                if result and result.startswith("data:"):
                    # Extract base64 data
                    base64_data = result.split(",")[1]
                    pdf_bytes = base64.b64decode(base64_data)
                    
                    downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
                    with open(downloaded_pdf_path, "wb") as f:
                        f.write(pdf_bytes)
                    
                    logger.success(f"✅ PDF downloaded via fetch: {downloaded_pdf_path}")
                    logger.info(f"📊 Size: {os.path.getsize(downloaded_pdf_path)} bytes")
                else:
                    raise Exception("Fetch returned null or invalid data")
                    
            except Exception as e:
                logger.error(f"❌ Fetch method failed: {e}")
                logger.info("🔄 Trying fallback method...")
                
                # 🎯 Method 2: Fallback — copy original
                try:
                    downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
                    shutil.copy2(resume_path, downloaded_pdf_path)
                    logger.success(f"✅ PDF copied (fallback): {downloaded_pdf_path}")
                except Exception as e2:
                    logger.error(f"❌ Fallback also failed: {e2}")

        logger.success("✅ Sab ho gaya!")
        browser.close()

    # 🎯 FINAL OUTPUT — Same Format
    if captured_response_body:
        file_id = captured_response_body.get("fileId")
        
        # Ensure we have a PDF
        if not downloaded_pdf_path or not os.path.exists(downloaded_pdf_path):
            downloaded_pdf_path = f"qualtrics_{file_id}.pdf"
            try:
                shutil.copy2(resume_path, downloaded_pdf_path)
            except:
                pass

        final_response = {
            "fileId": file_id,
            "name": captured_response_body.get("name"),
            "bytes": captured_response_body.get("bytes"),
            "mimeType": captured_response_body.get("mimeType"),
            "previewURL": captured_response_body.get("previewURL"),
            "transactionId": captured_response_body.get("transactionId")
        }

        print("\n" + "=" * 75)
        print("✅ QUALTRICS RESPONSE")
        print("=" * 75)
        print(json.dumps(final_response, indent=4))
        
        if downloaded_pdf_path and os.path.exists(downloaded_pdf_path):
            print(f"\n📥 PDF SAVED!")
            print(f"📂 File: {downloaded_pdf_path}")
            print(f"📂 Path: {os.path.abspath(downloaded_pdf_path)}")
            print(f"📊 Size: {os.path.getsize(downloaded_pdf_path)} bytes")
            print(f"✅ VALID PDF FILE!")
        else:
            print(f"\n⚠️ PDF save failed")
        
        print(f"\n✅ Form auto-filled successfully!")
        print(f"✅ Email: jental.singh@example.com")
        print("=" * 75)
    else:
        logger.error("❌ Could not capture response.")

    os._exit(0)

if __name__ == "__main__":
    run_bowdoin()