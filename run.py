"""FileBrain 启动入口"""
import sys
from pathlib import Path

# 确保 backend 包可导入
sys.path.insert(0, str(Path(__file__).parent))

from backend.main import main

if __name__ == "__main__":
    main()
