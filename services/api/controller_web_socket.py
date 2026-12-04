from fastapi import FastAPI, WebSocket
from dotenv import load_dotenv
from module_websockets.picking_websocket import picking_send_messages
from module_websockets.arrival_picking_websocket import arrival_pick_send_messages
from module_websockets.cluster_websocket import cluster_send_messages
from module_websockets.event_websocket import event_send_messages
from module_websockets.access import authenticate, visible_to
from fastapi.middleware.cors import CORSMiddleware
import asyncio
# Load environment variables
load_dotenv()

app = FastAPI()
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def _serve(websocket: WebSocket, sender):
    """Accept, check `?token=` (close 4401 without a valid one), then stream only what the user may see."""
    await websocket.accept()
    user = await authenticate(websocket)
    if user is not None:
        await sender(websocket, visible_to(user))


@app.websocket("/wspicking")
async def websocket_picking(websocket: WebSocket):
    await _serve(websocket, picking_send_messages)

@app.websocket("/wsarrivalpick")
async def websocket_arrival_pick(websocket: WebSocket):
    await _serve(websocket, arrival_pick_send_messages)

@app.websocket("/wscluster")
async def websocket_cluster(websocket: WebSocket):
    await _serve(websocket, cluster_send_messages)

@app.websocket("/wsevent")
async def websocket_event(websocket: WebSocket):
    await _serve(websocket, event_send_messages)

# Add this part if running the app directly with Uvicorn or another ASGI server
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8004)
