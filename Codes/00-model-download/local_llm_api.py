from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import Optional, List, Dict, Any, Union
import torch
import time
import uvicorn
import asyncio
from contextlib import asynccontextmanager

# 定义请求和响应的数据模型
class Message(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str = "local-model"
    messages: List[Message]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 512
    stream: Optional[bool] = False
    top_p: Optional[float] = 1.0
    frequency_penalty: Optional[float] = 0.0
    presence_penalty: Optional[float] = 0.0

class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Choice]
    usage: Usage

# 全局变量存储模型和tokenizer
model = None
tokenizer = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global model, tokenizer
    
    # 启动时加载模型
    print("正在加载模型...")
    local_model_path = "/workspace/Qwen/Qwen2.5-1.5B-Instruct" # 根据实际情况调整路径
    
    try:
        model = AutoModelForCausalLM.from_pretrained(
            local_model_path,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
            trust_remote_code=True,
            low_cpu_mem_usage=True
        )
        tokenizer = AutoTokenizer.from_pretrained(
            local_model_path,
            trust_remote_code=True
        )
        
        # 设置Qwen的chat_template
        qwen_template = "{% for message in messages %}"
        qwen_template += "{{'\\n\\n' + message['role'] + '\\n' + message['content'] + '\\n'}}"
        qwen_template += "{% endfor %}"
        qwen_template += "{% if add_generation_prompt %}"
        qwen_template += "{{ 'assistant\\n' }}"
        qwen_template += "{% endif %}"
        
        tokenizer.chat_template = qwen_template
        print("模型加载完成！")
    except Exception as e:
        print(f"模型加载失败: {e}")
        raise
    
    yield
    
    # 关闭时清理资源
    model = None
    tokenizer = None

app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"message": "Local LLM API Service"}

@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(request: ChatCompletionRequest):
    global model, tokenizer
    
    if not model or not tokenizer:
        raise HTTPException(status_code=500, detail="模型未加载")
    
    try:
        # 构建消息
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        # 应用聊天模板
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=4096)
        
        # 将输入移动到模型设备
        inputs = {key: val.to(model.device) for key, val in inputs.items()}
        
        # 生成响应
        start_time = time.time()
        with torch.no_grad():  # 禁用梯度计算以节省内存
            generated_ids = model.generate(
                **inputs,
                max_new_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                pad_token_id=tokenizer.eos_token_id,
                do_sample=True
            )
        end_time = time.time()
        
        # 解码生成的文本
        response_text = tokenizer.decode(
            generated_ids[0][len(inputs["input_ids"][0]):],
            skip_special_tokens=True
        )
        
        # 计算token使用情况
        prompt_tokens = len(inputs["input_ids"][0])
        completion_tokens = len(generated_ids[0]) - prompt_tokens
        total_tokens = prompt_tokens + completion_tokens
        
        # 构造响应
        response = ChatCompletionResponse(
            id=f"chatcmpl-{int(time.time())}",
            created=int(time.time()),
            model=request.model,
            choices=[
                Choice(
                    index=0,
                    message=Message(role="assistant", content=response_text.strip()),
                    finish_reason="stop"
                )
            ],
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens
            )
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)