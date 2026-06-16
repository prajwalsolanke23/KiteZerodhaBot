import asyncio
import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from live_monitor import RenkoKiteBot

app = FastAPI(title="Renko Kite Bot API")

# Enable CORS for the local React dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Localhost
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Bot Instance
bot = RenkoKiteBot()
bot.ui_mode = True  # Enable UI mode so it doesn't block terminal with input()

# Background task flag
monitoring_active = False

async def monitor_loop():
    """Background loop to continuously check market prices without blocking the API."""
    global monitoring_active
    monitoring_active = True
    print("Background market monitoring loop started...")
    
    while monitoring_active:
        try:
            # We run the synchronous check_market_close in a thread to not block the async loop
            await asyncio.to_thread(bot.check_market_close)
        except Exception as e:
            print(f"Error in background monitor: {e}")
        
        # Check every 60 seconds
        await asyncio.sleep(60)

@app.on_event("startup")
async def startup_event():
    # Start the background polling task
    asyncio.create_task(monitor_loop())

@app.on_event("shutdown")
async def shutdown_event():
    global monitoring_active
    monitoring_active = False

@app.get("/api/status")
async def get_status():
    """Returns the current state of the Renko bot."""
    direction = "NONE"
    if len(bot.bricks) > 0:
        direction = "GREEN" if bot.bricks[-1] == 1 else "RED"
        
    return {
        "status": "active" if monitoring_active else "inactive",
        "symbol": bot.symbol,
        "box_size": bot.box_size,
        "last_price": bot.last_price,
        "current_direction": direction,
        "brick_count": len(bot.bricks),
        "pending_signal": bot.pending_signal,
        # We send the last 50 bricks for visualization (1 = Green, -1 = Red)
        "recent_bricks": bot.bricks[-50:] if len(bot.bricks) > 0 else []
    }

class ExecuteCommand(BaseModel):
    action: str  # 'BUY_LONG' or 'SELL_SHORT'

@app.post("/api/execute")
async def execute_trade(command: ExecuteCommand):
    """Triggered by the Dashboard when the user hits EXECUTE."""
    if not bot.pending_signal:
        raise HTTPException(status_code=400, detail="No pending signal to execute.")
        
    if command.action != bot.pending_signal:
        raise HTTPException(status_code=400, detail=f"Action mismatch. Pending signal is {bot.pending_signal}")
    
    # We must run execute_kite_trade in a background thread because it launches Playwright
    # and Playwright blocks until the browser closes or finishes.
    print(f"[API] User approved execution of {command.action}")
    
    def run_trade():
        try:
            bot.execute_kite_trade(command.action)
        except Exception as e:
            print(f"[API] Error executing trade: {e}")
            
    asyncio.create_task(asyncio.to_thread(run_trade))
    
    return {"message": "Trade execution started successfully.", "action": command.action}

@app.post("/api/reject")
async def reject_trade():
    """Triggered by the Dashboard to reject a pending signal."""
    if not bot.pending_signal:
        raise HTTPException(status_code=400, detail="No pending signal to reject.")
    
    print(f"[API] User REJECTED execution of {bot.pending_signal}")
    bot.pending_signal = None
    
    return {"message": "Trade rejected successfully."}

if __name__ == "__main__":
    # Start the server on port 8000
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
