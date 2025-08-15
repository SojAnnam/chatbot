from httpx import stream
from openai import OpenAI
from fastapi import FastAPI, Form, Request, WebSocket
from typing import Annotated
from fastapi.templating import Jinja2Templates
from starlette.responses import HTMLResponse
from starlette.websockets import WebSocketDisconnect
import os
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()
templates = Jinja2Templates(directory="templates")
openai = OpenAI(
    api_key=os.getenv('OPENAI_API_SECRET_KEY')
)
chat_response = []

@app.get("/", response_class= HTMLResponse)
async def chat(request: Request):
    return templates.TemplateResponse("home.html", {"request": request,  "chat_responses": chat_response})

chat_log =[{'role': 'system',
            'content': 'You are my first chatbot assistant. It is a python project.'}]


@app.websocket("/ws")
async def chat(websocket: WebSocket):

    await websocket.accept()
    while True:
        user_input = await websocket.receive_text()
        chat_log.append({'role': 'user', 'content': user_input})
        chat_response.append(user_input)
        try:
            response = openai.chat.completions.create(
                model='gpt-4.1-nano-2025-04-14',
                messages= chat_log,
                temperature= 0.6,
                stream=True
            )
            ai_response =''

            for chunk in response:
                if chunk.choices[0].delta.content is not None:
                    ai_response += chunk.choices[0].delta.content
                    await websocket.send_text( chunk.choices[0].delta.content)
            chat_response.append(ai_response)

        except WebSocketDisconnect:
            print("WebSocket connection closed.")
        except Exception  as e:
            await websocket.send_text(f'Error: {str(e)}')
            break



@app.post("/", response_class= HTMLResponse)
async def chat(request: Request, user_input: Annotated[str, Form()]):

    chat_log.append({'role': 'user', 'content': user_input})
    chat_response.append(user_input)

    response = openai.chat.completions.create(
        model='gpt-4.1-nano-2025-04-14',
        messages= chat_log,
        temperature= 0.6
    )

    bot_response = response.choices[0].message.content
    chat_log.append({'role': 'assistant', 'content': bot_response})
    chat_response.append(bot_response)
    return templates.TemplateResponse("home.html", {"request":request,"chat_responses": chat_response})

@app.get("/image", response_class=HTMLResponse)
async def image_page(request:Request):
    return templates.TemplateResponse("image.html", {"request":request})

@app.post("/image", response_class= HTMLResponse)
async def image_create(request: Request, user_input: Annotated[str, Form()]):

    response = openai.images.generate(
        prompt= user_input,
        n= 1,
        size="256x256"
    )
    print(response)
    image_url = response.data[0].url
    return templates.TemplateResponse("image.html", {"request":request, "image_url": image_url})



