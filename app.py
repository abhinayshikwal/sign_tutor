import json, time
import av
import cv2
import streamlit as st
from streamlit_webrtc import webrtc_streamer
from hand_detector import HandDetector, draw
from scoring import finger_angles, compare, load_signs

st.title("Sign Language Tutor")
signs = load_signs()
if not signs:
    st.warning("Record a sign first")
    st.stop()
name = st.selectbox("Sign to practise", list(signs))
target = signs[name]

if "detector" not in st.session_state:
    st.session_state.detector = HandDetector()
    st.session_state.state = {"tip": ""}
detector = st.session_state.detector
state = st.session_state.state

def process(frame):
    img = cv2.flip(frame.to_ndarray(format="bgr24"), 1)
    points, world = detector.detect(img)
    text, state["tip"] = "Show your hand", ""
    if points:
        draw(img, points)
        score, tip = compare(finger_angles(world), target)
        text, state["tip"] = f"{score:.0f}  {tip}", tip
    cv2.putText(img, f"{name}: {text}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    return av.VideoFrame.from_ndarray(img, format="bgr24")

ctx = webrtc_streamer(
    key="tutor",
    video_frame_callback=process,
    media_stream_constraints={"video": True, "audio": False},
    async_processing=True,
)

@st.fragment(run_every=3)
def speak():
    if ctx.state.playing and state["tip"]:
        st.html(f"""<script>
        // {time.time()}
        speechSynthesis.cancel();
        speechSynthesis.speak(new SpeechSynthesisUtterance({json.dumps(state["tip"])}));
        </script>""", unsafe_allow_javascript=True)

speak()