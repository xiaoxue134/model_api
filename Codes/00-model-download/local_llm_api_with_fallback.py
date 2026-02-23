from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import time
import uvicorn
import sys
import os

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

# 尝试导入transformers和torch
transformers_available = False
model = None
tokenizer = None

try:
    from transformers import AutoModelForCausalLM, AutoTokenizer
    import torch
    transformers_available = True
    print("Transformers和Torch库可用")
except OSError as e:
    if "DLL" in str(e) or "c10.dll" in str(e):
        print(f"Torch DLL加载错误: {e}")
        print("警告: 由于DLL问题，无法加载本地模型。API将以模拟模式运行。")
    else:
        print(f"导入错误: {e}")
except ImportError as e:
    print(f"导入库失败: {e}")

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Local LLM API Service", "status": "running" if transformers_available else "dll-error"}

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    if not transformers_available:
        # 如果无法加载transformers，则返回模拟响应
        # 在实际部署中，您需要解决DLL问题后再启用真实模型
        last_message = request.messages[-1].content if request.messages else "Hello"
        
        # 模拟模型响应
        simulated_response = f"模拟响应: 收到您的消息 '{last_message}'。当前由于DLL加载问题，本地模型不可用。请解决torch DLL问题后再使用真实模型。"
        
        response = ChatCompletionResponse(
            id=f"chatcmpl-{int(time.time())}",
            created=int(time.time()),
            model=request.model,
            choices=[
                Choice(
                    index=0,
                    message=Message(role="assistant", content=simulated_response),
                    finish_reason="stop"
                )
            ],
            usage=Usage(
                prompt_tokens=len(last_message.split()),
                completion_tokens=len(simulated_response.split()),
                total_tokens=len(last_message.split()) + len(simulated_response.split())
            )
        )
        return response
    else:
        # 实际的模型调用逻辑
        global model, tokenizer
        
        if model is None or tokenizer is None:
            # 尝试加载模型
            try:
                local_model_path = "Qwen\\Qwen2___5-1___5B"  # 根据实际情况调整路径
                
                if os.path.exists(local_model_path):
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
                    print("模型加载成功！")
                else:
                    raise FileNotFoundError(f"模型路径不存在: {local_model_path}")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"模型加载失败: {str(e)}")
        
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
    print(f"API服务启动中...")
    print(f"Transformers可用: {transformers_available}")
    uvicorn.run(app, host="0.0.0.0", port=8000)