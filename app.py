import streamlit as st
from dotenv import load_dotenv
import os
import google.generativeai as genai
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
from urllib.parse import urlparse, parse_qs
from langdetect import detect
from deep_translator import GoogleTranslator

# Load environment variables
load_dotenv()

# Configure Google Gemini API
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"), transport="rest")

# Gemini Model Options
MODEL_OPTIONS = {
    "Gemini 1.5 Pro (High Quality)": "gemini-1.5-pro-latest",
    "Gemini 1.5 Flash (Faster)": "gemini-1.5-flash-latest",
}

# Function to extract video ID from different URL formats
def get_video_id(youtube_url):
    try:
        parsed_url = urlparse(youtube_url)
        if "youtube.com" in parsed_url.netloc:
            return parse_qs(parsed_url.query).get("v", [None])[0]
        elif "youtu.be" in parsed_url.netloc:
            return parsed_url.path.lstrip("/")
        else:
            return None
    except Exception:
        return None

# Function to get transcript and translate if needed
def extract_transcript_details(youtube_video_url):
    try:
        video_id = get_video_id(youtube_video_url)
        if not video_id:
            return None, "Invalid YouTube URL"

        transcript_text = YouTubeTranscriptApi.get_transcript(video_id)
        transcript = " ".join([i["text"] for i in transcript_text])

        # Detect language
        detected_lang = detect(transcript)
        if detected_lang != "en":
            st.warning(f"Detected language: {detected_lang}. Translating to English...")
            transcript = GoogleTranslator(source="auto", target="en").translate(transcript)

        return transcript, None
    except TranscriptsDisabled:
        return None, "⚠️ This video has no subtitles available."
    except Exception as e:
        return None, str(e)

# Function to generate summary using Gemini AI
def generate_gemini_content(transcript_text, model_name):
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(
            f"""You are a YouTube video summarizer. Summarize the following transcript 
            into key points (max 250 words): \n\n {transcript_text}"""
        )
        return response.text if hasattr(response, "text") else "Failed to generate summary."
    except Exception as e:
        return f"Error: {e}"

# Streamlit UI
st.set_page_config(page_title="YouTube Video Summarizer", layout="centered")

st.title("📺 YouTube Transcript to Notes Converter")
st.write("🔍 Extract and summarize transcripts from YouTube videos using Gemini AI.")

# User Input
youtube_link = st.text_input("📌 Enter YouTube Video Link:")

# Model Selection Dropdown
selected_model = st.selectbox("🤖 Select AI Model:", list(MODEL_OPTIONS.keys()))

# Display YouTube thumbnail
if youtube_link:
    video_id = get_video_id(youtube_link)
    if video_id:
        st.image(f"http://img.youtube.com/vi/{video_id}/0.jpg", use_container_width=True)
    else:
        st.error("⚠️ Invalid YouTube link. Please enter a valid URL.")

# Button to generate summary
if st.button("✨ Generate Summary"):
    transcript_text, error = extract_transcript_details(youtube_link)

    if error:
        st.error(f"❌ {error}")
    elif transcript_text:
        model_name = MODEL_OPTIONS[selected_model]
        summary = generate_gemini_content(transcript_text, model_name)
        st.markdown("## 📜 Detailed Notes:")
        st.write(summary)
    else:
        st.error("⚠️ Could not retrieve the transcript.")
