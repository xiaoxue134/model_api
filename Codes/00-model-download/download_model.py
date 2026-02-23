# coding = utf-8
from modelscope import snapshot_download

#下载多模态模型
# snapshot_download('Qwen/Qwen2.5-VL-3B-Instruct', cache_dir="./")

#下载文本语言模型
# snapshot_download('deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B', cache_dir="./")
snapshot_download('Qwen/Qwen2.5-1.5B', cache_dir="./")
# snapshot_download('Qwen/Qwen2.5-1.5B-Instruct', cache_dir="./")
                  
## 下载嵌入模型
# snapshot_download('AI-ModelScope/m3e-small', cache_dir="./")
# snapshot_download('AI-ModelScope/clip-vit-large-patch14', cache_dir="./")
                
    
