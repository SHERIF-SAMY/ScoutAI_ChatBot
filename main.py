from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import cv2
from ultralytics import YOLO
import tempfile
from langchain_community.chat_models import ChatOllama
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import os
import shutil
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize models
# Note: Ensure yolov8n-pose.pt is available or will be downloaded
model = YOLO("yolov8n-pose.pt")

# Initialize LLM
llm = ChatOllama(model="llama3")

# Memory Setup
store = {}

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return store[session_id]

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful assistant. Answer all questions to the best of your ability.",
        ),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}"),
    ]
)

chain = prompt | llm

with_message_history = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history",
)

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default_session"

import uuid

def extract_pose_info(video_path, output_path):
    cap = cv2.VideoCapture(video_path)
    
    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    
    # Initialize VideoWriter
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    poses = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        results = model(frame)
        
        # Write annotated frame
        annotated_frame = results[0].plot()
        out.write(annotated_frame)

        # Extract keypoints if available
        if results and results[0].keypoints:
             poses.append(results[0].keypoints.xy.tolist())
             
    cap.release()
    out.release()
    return poses

@app.post("/analyze/")
async def analyze_video(video: UploadFile = File(...)):
    try:
        # Create unique filenames
        unique_id = str(uuid.uuid4())
        temp_input = f"temp_{unique_id}.mp4"
        output_filename = f"processed_{unique_id}.mp4"
        output_path = os.path.join("static", output_filename)

        with open(temp_input, "wb") as buffer:
            shutil.copyfileobj(video.file, buffer)

        keypoints = extract_pose_info(temp_input, output_path)
        
        # Clean up temp input file
        os.unlink(temp_input)

        prompt_text = f"""
أنت مدرب كرة قدم مصري محترف (كابتن) متخصص في تحليل الأداء.
اللاعب رفع فيديو لتدريب، واحنا طلعنا بيانات حركة الجسم (Keypoints).

دي عينة من البيانات:
{keypoints[:5]}

◀️ المطلوب منك:
حلل الأداء ده باللهجة المصرية العامية، زي ما كابتن كورة مصري بيكلم اللعيبة بتوعه.

قسّم إجابتك لـ 4 نقط:

1️⃣ **ايه اللي مش مظبوط (الأخطاء)**
- قول له ايه الغلطات اللي باينة في وقفته أو حركته.

2️⃣ **ليه ده بيحصل (السبب)**
- فهمه ليه بيغلط (جسمه مش موزون، ركبته مش مفرودة، بيتحرك ببطء، إلخ).

3️⃣ **تعمل ايه عشان تتحسن (النصائح)**
- اديله نصائح عملية "من الآخر" عشان يظبط أداؤه في التمرين الجاي.

4️⃣ **ازاي تعملها صح (الشرح)**
- اشرح له الحركة الصح بتتعمل ازاي خطوة بخطوة.

🔒 **ملاحظات مهمة:**
- اتكلم مصري عامية (يا كابتن، يا بطل، عاش، إلخ).
- بلاش لغة عربية فصحى، وبلاش إنجليزي إلا في المصطلحات الفنية المعروفة.
- ركّز على الكورة والتحليل الفني.
- خلي كلامك مشجع بس صريح.
"""

        response = llm.invoke(prompt_text)
        return {
            "feedback": response.content,
            "video_url": f"/static/{output_filename}"
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
@app.post("/chat/")
async def chat(request: ChatRequest):
    try:
        response = with_message_history.invoke(
            {"input": request.message},
            config={"configurable": {"session_id": request.session_id}},
        )
        return {"response": response.content}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/")
async def read_index():
    return JSONResponse(content={"message": "Welcome to ScoutAi API. Visit /static/index.html for the UI."})
