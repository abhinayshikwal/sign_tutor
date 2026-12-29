import subprocess, sys, time

CODE = "import sys, pyttsx3; e = pyttsx3.init(); e.say(sys.argv[1]); e.runAndWait()"
process, last_time = None, 0

def speak(text):
    global process, last_time
    busy = process is not None and process.poll() is None
    if busy or time.time() - last_time < 3:
        return
    process = subprocess.Popen([sys.executable, "-c", CODE, text])
    last_time = time.time()