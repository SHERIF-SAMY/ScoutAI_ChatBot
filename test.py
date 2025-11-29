from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
import cv2
from ultralytics import YOLO
import tempfile
from langchain_community.chat_models import ChatOllama

app = FastAPI()
model = YOLO("yolov8n-pose.pt")
llm = ChatOllama(model="llama3")

def extract_pose_info(video_path):
    cap = cv2.VideoCapture(video_path)
    poses = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        results = model(frame)
        poses.append(results[0].keypoints.xy.tolist())
    cap.release()
    return poses

@app.post("/analyze/")
async def analyze_video(video: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp:
        temp.write(await video.read())
        temp_path = temp.name

    keypoints = extract_pose_info(temp_path)

    prompt = f"""
    أنت مدرب كرة قدم محترف.
    اللاعب رفع فيديو تدريب.
    دي بيانات النقاط بتاعته: {keypoints[:5]}

    • طلع الأخطاء اللي بيعملها
    • اديلو نصايح عملية
    • وضّحلو إزاي يحسن الأداء
    """

    response = llm.invoke(prompt)

    return {"feedback": response}
