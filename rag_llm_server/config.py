import os
from pathlib import Path
from dotenv import load_dotenv

# 固定加载 rag_llm_server/.env, 避免从其他目录启动时读不到配置
load_dotenv(Path(__file__).with_name(".env"))

class Config:
    VOLC_AK = os.getenv("VOLC_ACCESS_KEY")
    VOLC_SK = os.getenv("VOLC_SECRET_KEY")
    ARK_ENDPOINT_ID = os.getenv("ARK_ENDPOINT_ID")
    ARK_API_KEY = os.getenv("ARK_API_KEY")

    RTC_APP_ID = os.getenv("RTC_APP_ID")
    RTC_APP_KEY = os.getenv("RTC_APP_KEY")

    # 豆包语音服务 (ASR/TTS)
    ASR_API_KEY = os.getenv("ASR_API_KEY")
    ASR_RESOURCE_ID = os.getenv("ASR_RESOURCE_ID", "volc.seedasr.sauc.duration")
    TTS_APP_ID = os.getenv("TTS_APP_ID")
    TTS_TOKEN = os.getenv("TTS_TOKEN")
    TTS_RESOURCE_ID = os.getenv("TTS_RESOURCE_ID", "volc.service_type.10029")
    TTS_VOICE_TYPE = os.getenv("TTS_VOICE_TYPE", "zh_male_wennuanahu_moon_bigtts")

    SERVER_URL = os.getenv("SERVER_URL")

settings = Config()