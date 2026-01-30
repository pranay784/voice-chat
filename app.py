import streamlit as st
import speech_recognition as sr
import openai
from gtts import gTTS
import io
import base64

# Page config
st.set_page_config(
    page_title="Nico Robin AI",
    page_icon="🌸",
    layout="centered"
)

# Custom CSS to hide elements and style chat
st.markdown("""
<style>
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .stChatMessage[data-testid="stChatMessageUser"] {
        background-color: #f0f2f6;
    }
    .stChatMessage[data-testid="stChatMessageAssistant"] {
        background-color: #e6e6fa;
    }
    /* Hide the audio player if we use standard st.audio, 
       but we will use custom HTML instead for true invisibility */
</style>
""", unsafe_allow_html=True)

st.title("🌸 Nico Robin AI")
st.caption("Archaeologist of the Straw Hat Pirates")

# --- Helper: Auto-play Audio (Hidden) ---
def autoplay_audio(audio_bytes):
    """
    Auto-plays audio without showing a player.
    """
    b64 = base64.b64encode(audio_bytes).decode()
    md = f"""
        <audio autoplay style="display:none;">
        <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
        </audio>
    """
    st.markdown(md, unsafe_allow_html=True)

# OpenRouter Client
api_key = None
try:
    with open("acree api", "r") as f:
        lines = f.readlines()
        if len(lines) > 0:
            api_key = lines[0].strip()
except FileNotFoundError:
    pass

if not api_key:
    api_key = st.text_input("Enter OpenRouter API Key", type="password")
    if not api_key:
        st.warning("Please provide an API Key.")
        st.stop()

# Initialize Client
client = openai.OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    default_headers={
        "HTTP-Referer": "http://localhost:8501", 
        "X-Title": "Nico Robin Chatbot"
    }
)

# Chat History
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Display Chat History
for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # We generally do NOT autoplay old messages on re-run, 
        # only the new one. So no audio player needed here for "flow".

# Input
audio_value = st.audio_input("Speak to Robin (Click microphone)")

if audio_value:
    with st.spinner("Listening..."):
        # 1. STT
        r = sr.Recognizer()
        user_text = ""
        try:
            with sr.AudioFile(audio_value) as source:
                audio_data = r.record(source)
                user_text = r.recognize_google(audio_data)
        except Exception as e:
            st.error(f"Couldn't hear you: {e}")
        
        if user_text:
            # Check if we already processed this exact audio input (Streamlit rerun handling)
            # Simple check: compare with last user message
            if not st.session_state.chat_history or st.session_state.chat_history[-1]["content"] != user_text:
                
                st.session_state.chat_history.append({"role": "user", "content": user_text})
                # Rerun to show user message immediately? 
                # Actually, displaying it now is fine, preventing dupes is key.
                
                with st.chat_message("user"):
                    st.markdown(user_text)

                # 2. LLM
                messages = [
                    {"role": "system", "content": "You are Nico Robin from One Piece. You are the archaeologist of the Straw Hat Pirates. You are calm, wise, intellectual, and polite. You often have a dark, macabre sense of humor which you state very calmly. You care deeply about your captain Luffy and your crewmates. Keep your responses relatively concise but filled with your personality. Call the user 'Navigator-san' or 'San' if unknown."}
                ]
                for msg in st.session_state.chat_history:
                    if "content" in msg:
                        messages.append({"role": msg["role"], "content": msg["content"]})
                
                assistant_text = "..."
                try:
                    response = client.chat.completions.create(
                        model="arcee-ai/trinity-large-preview:free",
                        messages=messages,
                    )
                    assistant_text = response.choices[0].message.content
                except Exception as e:
                    assistant_text = f"Error: {e}"

                # 3. TTS (gTTS)
                audio_bytes = None
                try:
                    tts = gTTS(text=assistant_text, lang='en', tld='co.uk') 
                    fp = io.BytesIO()
                    tts.write_to_fp(fp)
                    audio_bytes = fp.getvalue()
                except Exception as e:
                    st.error(f"Voice generation failed: {e}")

                # Update State
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": assistant_text,
                    # We store audio bytes if we want to replay later, but for now we just play once
                })

                with st.chat_message("assistant"):
                    st.markdown(assistant_text)
                    if audio_bytes:
                        autoplay_audio(audio_bytes)
            else:
                # If rerun and already in history, just show it (handled by top loop)
                pass
