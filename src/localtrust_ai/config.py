"""
    ________                _____                   __
   / ____/ /___  _      __ / ___/___  ___  ___  ___/  /
  / /_  / // __ \ | /| / /\__ \/ __ \/ _ \/ _ \/ __  / 
 / __/ / // /_/ / |/ |/ /___/ / /_/ /  __/  __/ /_/ /  
/_/   /_/ \____/|__/|__//____/ .___/\___/\___/\__,_/   
                            /_/                        

Configuration utilities
"""
from pydantic import BaseModel

class Settings(BaseModel):
    app_name: str = "LocalTrust AI"
    sqlite_path: str = "localtrust.db"
    max_model_bytes: int = 20 * 1024 * 1024  # 20MB
    api_key_header: str = "X-API-Key"
    api_key: str = "dev-localtrust-key"  # cambia in prod

settings = Settings()
