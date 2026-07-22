const API_BASE_URL = "http://localhost:8000";
const API_CHAT_URL = `${API_BASE_URL}/v1/chat/completions`;
const SYSTEM_PROMPT = "You are Qwen, created by Alibaba Cloud.";

// 状态
let conversations = JSON.parse(localStorage.getItem("chat_conversations")) || [];
let currentConversationId = localStorage.getItem("chat_current_id") || null;
let isGenerating = false;
let abortController = null;
let currentFile = null;

// DOM 元素
const elements = {
  conversationList: document.getElementById("conversationList"),
  messages: document.getElementById("messages"),
  messageInput: document.getElementById("messageInput"),
  sendBtn: document.getElementById("sendBtn"),
  stopBtn: document.getElementById("stopBtn"),
  newChatBtn: document.getElementById("newChatBtn"),
  fileInput: document.getElementById("fileInput"),
  fileName: document.getElementById("fileName")
};

// 初始化
function init() {
  if (conversations.length === 0) {
    createConversation();
  } else if (!currentConversationId || !getConversation(currentConversationId)) {
    currentConversationId = conversations[0].id;
  }
  bindEvents();
  renderConversationList();
  renderMessages();
}

// 事件绑定
function bindEvents() {
  elements.newChatBtn.addEventListener("click", createConversation);
  elements.sendBtn.addEventListener("click", sendMessage);
  elements.stopBtn.addEventListener("click", stopGeneration);
  elements.fileInput.addEventListener("change", handleFileSelect);
  
  elements.messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  
  elements.messageInput.addEventListener("input", autoResizeTextarea);
}

function autoResizeTextarea() {
  const el = elements.messageInput;
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 200) + "px";
}

// 会话管理
function createConversation() {
  const newConv = {
    id: generateId(),
    title: "新对话",
    createdAt: Date.now(),
    updatedAt: Date.now(),
    messages: [{ role: "system", content: SYSTEM_PROMPT }]
  };
  conversations.unshift(newConv);
  currentConversationId = newConv.id;
  saveConversations();
  renderConversationList();
  renderMessages();
}

function getConversation(id) {
  return conversations.find(c => c.id === id);
}

function deleteConversation(id, event) {
  event.stopPropagation();
  conversations = conversations.filter(c => c.id !== id);
  if (conversations.length === 0) {
    createConversation();
  } else if (currentConversationId === id) {
    currentConversationId = conversations[0].id;
  }
  saveConversations();
  renderConversationList();
  renderMessages();
}

function switchConversation(id) {
  currentConversationId = id;
  saveConversations();
  renderConversationList();
  renderMessages();
}

function updateConversationTitle(conversation, content) {
  const title = content.trim().slice(0, 20) || "新对话";
  conversation.title = title;
  saveConversations();
  renderConversationList();
}

function saveConversations() {
  localStorage.setItem("chat_conversations", JSON.stringify(conversations));
  localStorage.setItem("chat_current_id", currentConversationId);
}

function generateId() {
  return "conv_" + Math.random().toString(36).substr(2, 9);
}

// 渲染
function renderConversationList() {
  elements.conversationList.innerHTML = "";
  conversations.forEach(conv => {
    const item = document.createElement("div");
    item.className = `conversation-item ${conv.id === currentConversationId ? "active" : ""}`;
    item.innerHTML = `
      <span class="title">${escapeHtml(conv.title)}</span>
      <button class="delete-btn" title="删除">×</button>
    `;
    item.addEventListener("click", () => switchConversation(conv.id));
    item.querySelector(".delete-btn").addEventListener("click", (e) => deleteConversation(conv.id, e));
    elements.conversationList.appendChild(item);
  });
}

function renderMessages() {
  const conv = getConversation(currentConversationId);
  if (!conv) return;
  
  elements.messages.innerHTML = "";
  
  if (conv.messages.length <= 1) {
    elements.messages.innerHTML = `<div class="empty-state">开始一个新的对话吧</div>`;
    return;
  }
  
  conv.messages.forEach((msg, index) => {
    if (msg.role === "system") return;
    appendMessageToDOM(msg, index);
  });
  
  scrollToBottom();
}

function appendMessageToDOM(msg, index) {
  const div = document.createElement("div");
  div.className = `message ${msg.role}`;
  div.dataset.index = index;
  
  const avatarText = msg.role === "user" ? "U" : "AI";
  const isLastAssistant = msg.role === "assistant" && index === getCurrentMessages().length - 1;
  const actions = msg.role === "assistant" ? `
    <div class="message-actions">
      <button onclick="copyMessage(${index})">复制</button>
      ${isLastAssistant && !isGenerating ? `<button onclick="regenerateMessage()">重新生成</button>` : ""}
    </div>
  ` : "";
  
  div.innerHTML = `
    <div class="message-content-wrapper">
      <div class="avatar ${msg.role}">${avatarText}</div>
      <div class="message-body">
        ${renderMarkdown(msg.content)}
        ${actions}
      </div>
    </div>
  `;
  
  elements.messages.appendChild(div);
}

function getCurrentMessages() {
  const conv = getConversation(currentConversationId);
  return conv ? conv.messages : [];
}

function scrollToBottom() {
  elements.messages.scrollTop = elements.messages.scrollHeight;
}

// Markdown 渲染
function renderMarkdown(text) {
  if (!text) return "";

  // 1. 先提取代码块，用占位符保护起来
  const codeBlocks = [];
  let html = text.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
    const placeholder = `__CODE_BLOCK_${codeBlocks.length}__`;
    codeBlocks.push(`<pre><code class="language-${lang || "text"}">${escapeHtml(code.trim())}</code></pre>`);
    return placeholder;
  });

  // 2. 转义剩余 HTML
  html = escapeHtml(html);

  // 3. 在进一步处理前恢复代码块
  html = html.replace(/__CODE_BLOCK_(\d+)__/g, (match, index) => codeBlocks[index]);

  // 4. 行内代码
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

  // 5. 标题
  html = html.replace(/^### (.*$)/gim, "<h3>$1</h3>");
  html = html.replace(/^## (.*$)/gim, "<h2>$1</h2>");
  html = html.replace(/^# (.*$)/gim, "<h1>$1</h1>");

  // 6. 粗体、斜体
  html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\*([^*]+)\*/g, "<em>$1</em>");

  // 7. 段落 - 按空行分段，跳过已是块级 HTML 的行
  html = html.split("\n\n").map(p => {
    p = p.trim();
    if (!p) return "";
    // 已是块级元素（代码、标题）
    if (/^<(pre|h[1-6]|ul|ol|blockquote)/i.test(p)) return p;
    // 列表项行
    if (/^<li>/i.test(p)) return `<ul>${p}</ul>`;
    return `<p>${p}</p>`;
  }).join("");

  return html;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function handleFileSelect(e) {
  const file = e.target.files[0];
  if (!file) return;
  currentFile = file;
  elements.fileName.textContent = `已选择: ${file.name}`;
}

window.copyMessage = function(index) {
  const msg = getCurrentMessages()[index];
  if (msg) navigator.clipboard.writeText(msg.content);
};

// 发送与生成
async function sendMessage() {
  const content = elements.messageInput.value.trim();
  if (!content && !currentFile) return;
  if (isGenerating) return;
  
  const conv = getConversation(currentConversationId);
  
  let finalContent = content;
  if (currentFile) {
    finalContent += `\n\n[已上传文件: ${currentFile.name}]`;
    currentFile = null;
    elements.fileName.textContent = "";
    elements.fileInput.value = "";
  }
  
  conv.messages.push({ role: "user", content: finalContent });
  conv.updatedAt = Date.now();
  
  if (conv.messages.filter(m => m.role === "user").length === 1) {
    updateConversationTitle(conv, finalContent);
  }
  
  saveConversations();
  renderConversationList();
  renderMessages();
  
  elements.messageInput.value = "";
  elements.messageInput.style.height = "auto";
  
  await generateResponse();
}

async function generateResponse(regenerate = false) {
  const conv = getConversation(currentConversationId);
  if (!conv) return;
  
  if (regenerate) {
    while (conv.messages.length > 0 && conv.messages[conv.messages.length - 1].role === "assistant") {
      conv.messages.pop();
    }
  }
  
  conv.messages.push({ role: "assistant", content: "" });
  const assistantIndex = conv.messages.length - 1;
  
  renderMessages();
  setGeneratingState(true);
  
  abortController = new AbortController();
  
  try {
    const response = await fetch(API_CHAT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "local-model",
        messages: conv.messages.slice(0, -1),
        temperature: 0.7,
        max_tokens: 512,
        stream: true
      }),
      signal: abortController.signal
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${await response.text()}`);
    }
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let fullContent = "";
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const chunk = decoder.decode(value, { stream: true });
      const lines = chunk.split("\n");
      
      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const data = line.slice(6);
        if (data === "[DONE]") continue;
        
        try {
          const parsed = JSON.parse(data);
          const delta = parsed.choices?.[0]?.delta?.content;
          if (delta) {
            fullContent += delta;
            conv.messages[assistantIndex].content = fullContent;
            updateLastMessageInDOM(fullContent);
          }
        } catch (e) {
          console.error("Parse SSE error:", e);
        }
      }
    }
    
    conv.updatedAt = Date.now();
    saveConversations();
    renderConversationList();
    
  } catch (error) {
    if (error.name === "AbortError") {
      conv.messages[assistantIndex].content += "\n\n[已停止生成]";
    } else {
      conv.messages[assistantIndex].content = `请求出错：${error.message}`;
    }
    renderMessages();
    saveConversations();
  } finally {
    setGeneratingState(false);
    abortController = null;
  }
}

function updateLastMessageInDOM(content) {
  const assistantMessages = elements.messages.querySelectorAll(".message.assistant");
  const lastMsg = assistantMessages[assistantMessages.length - 1];
  if (lastMsg) {
    const body = lastMsg.querySelector(".message-body");
    body.innerHTML = renderMarkdown(content);
    scrollToBottom();
  }
}

function setGeneratingState(generating) {
  isGenerating = generating;
  elements.sendBtn.style.display = generating ? "none" : "block";
  elements.stopBtn.style.display = generating ? "block" : "none";
  renderMessages();
}

function stopGeneration() {
  if (abortController) {
    abortController.abort();
  }
}

window.regenerateMessage = function() {
  if (isGenerating) return;
  generateResponse(true);
};

// 启动
init();
