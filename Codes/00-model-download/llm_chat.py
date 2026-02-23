from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
import os
import time

# 改成本地模型路径
local_model_path = "Qwen\\Qwen2___5-1___5B"

# 加载模型和tokenizer
model = AutoModelForCausalLM.from_pretrained(
    local_model_path,
    torch_dtype=torch.float16,
    device_map="cpu",
    low_cpu_mem_usage=True,
    trust_remote_code=True
)
tokenizer = AutoTokenizer.from_pretrained(
    local_model_path,
    trust_remote_code=True
)

# 手动设置Qwen的chat_template
qwen_template = "{% for message in messages %}"
qwen_template += "{{'<|im_start|>' + message['role'] + '\n' + message['content'] + '<|im_end|>' + '\n'}}"
qwen_template += "{% endfor %}"
qwen_template += "{% if add_generation_prompt %}"
qwen_template += "{{ '<|im_start|>assistant\n' }}"
qwen_template += "{% endif %}"

tokenizer.chat_template = qwen_template

def chat_with_text(prompt):
    messages = [
        {"role": "system", "content": "You are Qwen, created by Alibaba Cloud."},
        {"role": "user", "content": prompt}
    ]

    # 使用设置好的模板
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

   
    generated_ids = model.generate(
        **model_inputs,
        max_new_tokens=512,
        pad_token_id=tokenizer.eos_token_id
    )
    end_time = time.time()

    response = tokenizer.decode(
        generated_ids[0][len(model_inputs.input_ids[0]):],
        skip_special_tokens=True
    )
    return response, end_time - start_time

if __name__ == '__main__':
    print("输入'quit'退出对话")
    while True:
        try:
            prompt = input("用户: ").strip()
            if prompt.lower() == 'quit':
                break
            start_time = time.time()
            answer, elapsed_time = chat_with_text(prompt)
            print(f"耗时: {elapsed_time:.2f}秒\n{'='*40}")
            print(f"助手: {answer}\n{'='*40}")
          
        except KeyboardInterrupt:
            break
