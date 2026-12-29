import asyncio, os, random, time
import av
import cv2
import edge_tts
import pandas as pd
import streamlit as st
from streamlit_webrtc import webrtc_streamer
from hand_detector import HandDetector, draw
from scoring import finger_angles, compare, load_signs
from hand_animation import hand_svg

st.set_page_config(page_title="SignCoach", page_icon="🤟", layout="wide")
st.markdown("""<style>
.stApp {background: radial-gradient(circle at top left, #312e81, #0f172a 55%);}
.hero {padding:20px 28px; border-radius:18px; margin-bottom:18px;
       background:linear-gradient(90deg,#7c3aed,#06b6d4);}
.hero h1 {margin:0; padding:0; color:white;}
.hero p {margin:4px 0 0; color:white;}
</style>
<div class="hero"><h1>🤟 SignCoach</h1>
<p>Show a sign. Get spoken, finger-by-finger coaching.</p></div>""",
            unsafe_allow_html=True)

PRAISE = ["Nice, that looks great!", "Yes, you've got it!",
          "Perfect. Hold it right there.", "Lovely work, that's spot on."]
HELP = ["Almost there. {}.", "Good try! Now {}.", "You're close. Just {}.", "Small fix: {}."]


@st.cache_data(show_spinner=False, max_entries=200)
def make_voice(text):
    async def run():
        audio = b""
        async for part in edge_tts.Communicate(text, "en-US-AvaNeural").stream():
            if part["type"] == "audio":
                audio += part["data"]
        return audio
    return asyncio.run(run())


signs = load_signs()
if not signs:
    st.warning("Record a sign first: python record_signs.py six")
    st.stop()

ss = st.session_state
if "detector" not in ss:
    ss.detector, ss.state = HandDetector(), {}
    ss.best, ss.audio, ss.spoken_at, ss.last, ss.sign = {}, None, 0, "", None
detector, state = ss.detector, ss.state

left, right = st.columns([3, 2], gap="large")
with right:
    name = st.selectbox("🎯 Sign to practise", list(signs))
    if ss.sign != name:
        ss.sign, ss.audio = name, None
        state.update(tip="", score=0)
    photo = os.path.join("images", f"{name}.jpg")
    if os.path.exists(photo):
        st.image(photo, caption=f"Copy this: {name}")
    else:
        st.info("No photo yet. Record this sign again to add one.")
with right:
    svg = hand_svg(name)
    if svg:
        st.image(svg, width=300)
target = signs[name]


def process(frame):
    img = cv2.flip(frame.to_ndarray(format="bgr24"), 1)
    points, world = detector.detect(img)
    if points:
        draw(img, points)
        score, tip = compare(finger_angles(world), target)
        state.update(score=int(score), tip=tip)
    else:
        state.update(score=0, tip="")
    return av.VideoFrame.from_ndarray(img, format="bgr24")


with left:
    ctx = webrtc_streamer(
        key="tutor",
        video_frame_callback=process,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True,
    )


@st.fragment(run_every=1)
def coach():
    score, tip = state.get("score", 0), state.get("tip", "")
    st.progress(score, text=f"Match: {score}%")
    if ctx.state.playing and tip:
        st.subheader(tip)
        ss.best[name] = max(score, ss.best.get(name, 0))
        if time.time() - ss.spoken_at > 5:
            if tip == "Good job!":
                options = PRAISE
            else:
                options = [h.format(tip[0].lower() + tip[1:]) for h in HELP]
            ss.last = random.choice([o for o in options if o != ss.last])
            try:
                ss.audio = make_voice(ss.last)
            except Exception:
                st.caption("Voice unavailable. Check your internet.")
            ss.spoken_at = time.time()
        if ss.audio:
            st.audio(ss.audio, format="audio/mp3", autoplay=True)
    if ss.best:
        st.markdown("#### 📈 Your best scores")
        st.bar_chart(pd.DataFrame({"Best score": ss.best}), color="#22d3ee")


with left:
    coach()
