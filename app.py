import asyncio, math, os, time
import altair as alt
import av
import cv2
import edge_tts
import pandas as pd
import streamlit as st
from streamlit_webrtc import webrtc_streamer
from hand_detector import HandDetector, draw
from scoring import finger_angles, compare, load_signs, FINGERS
from hand_animation import hand_svg

st.set_page_config(page_title="SignCoach", page_icon="🤟", layout="wide")
st.markdown("""<style>
.stApp {background: radial-gradient(circle at top left, #312e81, #0f172a 55%);}
.card {padding:18px; border-radius:14px; background:#1e293b; color:white;
       font-size:26px; border-left:8px solid #22d3ee; margin:10px 0;}
</style>""", unsafe_allow_html=True)
st.title("🤟 SignCoach")

signs = load_signs()
if not signs:
    st.warning("Record a sign first: python record_signs.py six")
    st.stop()


# thumb must touch this fingertip: sign -> (finger name, landmark number)
TOUCH = {"six": ("little", 20), "seven": ("ring", 16),
         "eight": ("middle", 12), "nine": ("index", 8)}


def phrases(sign):
    nice = sign.replace("letter_", "letter ").replace("_", " ")
    out = {
        "greet": f"Hello! Hope you are doing good. Let's learn {nice}.",
        "show": "Firstly, show me your hand.",
        "palm": "Good. Now turn your palm toward the camera, like the model hand.",
        "done": f"Perfect! You are done. That is {nice}.",
    }
    for finger in FINGERS:
        for action in ("bend", "straighten"):
            out[f"{action} {finger}"] = f"Now {action} your {finger} finger."
    if sign in TOUCH:
        out["touch"] = f"Now touch your {TOUCH[sign][0]} finger with your thumb."
    return out


@st.cache_data(show_spinner="Getting your coach ready...")
def voices(sign):
    async def one(text):
        audio = b""
        async for part in edge_tts.Communicate(text, "en-US-AvaNeural").stream():
            if part["type"] == "audio":
                audio += part["data"]
        return audio

    async def every():
        texts = phrases(sign)
        return dict(zip(texts, await asyncio.gather(*map(one, texts.values()))))
    return asyncio.run(every())


ss = st.session_state
if "detector" not in ss:
    ss.detector, ss.state, ss.best, ss.sign = HandDetector(), {}, {}, None
detector, state = ss.detector, ss.state

left, right = st.columns([3, 2], gap="large")
with right:
    name = st.selectbox("🎯 Sign to practise", list(signs))
    svg = hand_svg(name)
    if svg:
        st.markdown("**Copy this hand**")
        st.image(svg, width=340)
    else:
        st.info(f"Run: python record_signs.py {name}")
    # your own picture for a sign: save it as refs/six.jpg, refs/seven.jpg ...
    picture = os.path.join("refs", f"{name}.jpg")
    if os.path.exists(picture):
        st.image(picture, width=340, caption=name)
    again = st.button("🔁 Start lesson again")
target, texts = signs[name], phrases(name)
try:
    audio = voices(name)  # made once, so the lesson has no voice delay
except Exception:
    audio = {}
    st.warning("Voice unavailable. Check your internet. Text coaching still works.")


def reset():
    ss.step, ss.key, ss.free, ss.history, ss.start = "greet", None, 0, [], time.time()
    state.update(diffs=None, score=0, msg="Press START to begin")


if ss.sign != name or again:
    ss.sign = name
    reset()


def process(frame):
    img = cv2.flip(frame.to_ndarray(format="bgr24"), 1)
    points, world = detector.detect(img)
    if points:
        draw(img, points)
        live = finger_angles(world)
        score, apart = int(compare(live, target)[0]), False
        if name in TOUCH:
            tip, thumb = world[TOUCH[name][1]], world[4]
            gap = math.dist((tip.x, tip.y, tip.z), (thumb.x, thumb.y, thumb.z))
            wrist, mid = world[0], world[9]
            palm = math.dist((wrist.x, wrist.y, wrist.z), (mid.x, mid.y, mid.z))
            apart = gap > 0.35 * palm  # lower number = stricter
        if apart:
            score = min(score, 70)
        state.update(diffs=[a - b for a, b in zip(live, target)], score=score, apart=apart)
    else:
        state.update(diffs=None, score=0)
    h, w = img.shape[:2]
    cv2.rectangle(img, (0, h - 70), (w, h), (40, 20, 20), -1)
    msg = state.get("msg", "")
    scale = min(0.8, (w - 20) / max(1, cv2.getTextSize(msg, 0, 1, 2)[0][0]))
    cv2.putText(img, msg, (10, h - 40), 0, scale, (255, 255, 255), 2)
    cv2.putText(img, f"Match: {state.get('score', 0)}%", (10, h - 12), 0, 0.6, (0, 255, 255), 2)
    return av.VideoFrame.from_ndarray(img, format="bgr24")


ice = [{"urls": ["stun:stun.l.google.com:19302"]}]
try:  # optional TURN server, set in Streamlit Cloud "Secrets"
    ice.append({"urls": [st.secrets["TURN_URL"]], "username": st.secrets["TURN_USER"],
                "credential": st.secrets["TURN_PASS"]})
except Exception:
    pass

with left:
    ctx = webrtc_streamer(key="tutor", video_frame_callback=process,
                          rtc_configuration={"iceServers": ice},
                          media_stream_constraints={"video": True, "audio": False},
                          async_processing=True)


def say(key):
    if ss.key != key:
        ss.key = key
        ss.free = time.time() + (len(audio[key]) / 6000 + 0.4 if key in audio else 2.5)
        state["msg"] = texts[key]


@st.fragment(run_every=0.5)
def coach():
    diffs, score = state.get("diffs"), state.get("score", 0)
    if ctx.state.playing:
        if ss.step != "done":
            ss.history.append({"Seconds": round(time.time() - ss.start, 1), "Match %": score})
            ss.best[name] = max(score, ss.best.get(name, 0))
        if time.time() >= ss.free:  # never cut off the previous sentence
            if ss.step == "greet":
                say("greet")
                ss.step = "show"
            elif ss.step == "show":
                say("show")
                if diffs:
                    ss.step = "palm"
            elif ss.step == "palm":
                say("palm")
                ss.step = "fingers"
            elif ss.step == "fingers":
                if not diffs:
                    say("show")
                else:
                    wrong = [(f, d) for f, d in zip(FINGERS, diffs) if abs(d) > 25]
                    if wrong:
                        finger, d = wrong[0]
                        say(f"{'bend' if d > 0 else 'straighten'} {finger}")
                    elif state.get("apart"):
                        say("touch")
                    else:
                        say("done")
                        ss.step = "done"
    st.progress(score, text=f"Match: {score}%")
    st.markdown(f'<div class="card">{state.get("msg", "")}</div>', unsafe_allow_html=True)
    if ctx.state.playing and ss.key in audio:
        st.audio(audio[ss.key], format="audio/mp3", autoplay=True)


with left:
    coach()

st.divider()
progress, how = st.tabs(["📈 My progress", "🧭 How it works"])
with how:
    st.graphviz_chart("""digraph { rankdir=LR; node [shape=box style="rounded,filled" fillcolor="#c7d2fe"];
    "Camera sees you" -> "Finds 21 points\\non your hand" -> "Measures how bent\\neach finger is"
    -> "Compares with the\\ncorrect sign" -> "All fingers right?" [shape=diamond];
    "All fingers right?" -> "Perfect!" [label="yes"];
    "All fingers right?" -> "Tells you which\\nfinger to fix" [label="no"];
    "Tells you which\\nfinger to fix" -> "Camera sees you"; }""")


@st.fragment(run_every=3)
def charts():
    if not ss.history:
        st.info("Start a lesson to see your graphs.")
        return
    y = alt.Y("Match %:Q", scale=alt.Scale(domain=[0, 100]))
    st.subheader("This lesson")
    st.caption("Line going up means your hand is getting closer to the sign. "
               "100% is an exact match. 0% usually means no hand was seen.")
    st.altair_chart(alt.Chart(pd.DataFrame(ss.history)).mark_line().encode(
        x="Seconds:Q", y=y), use_container_width=True)
    st.subheader("Best score for each sign")
    st.caption("Taller bar = better. Shorter bars are the signs to practise more.")
    best = pd.DataFrame({"Sign": list(ss.best), "Match %": list(ss.best.values())})
    st.altair_chart(alt.Chart(best).mark_bar(size=45).encode(x="Sign:N", y=y),
                    use_container_width=True)


with progress:
    charts()
