
import React, { useEffect, useRef, useState } from "react";
import axios from "axios";
import {
  Plus,
  MessageSquare,
  Send,
  Bot,
  User,
  Sparkles,  
  Menu,
  X
} from "lucide-react";
import "./App.css";

const API = "http://localhost:8000";

function App() {
  const [conversations, setConversations] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileSidebar, setMobileSidebar] = useState(false);

  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const fetchConversations = async () => {
    try {
      const res = await axios.get(`${API}/conversations`);
      setConversations(res.data);
    } catch (error) {
      console.error("Failed to load conversations:", error);
    }
  };

  const createConversation = async () => {
    try {
      const res = await axios.post(`${API}/conversations`);

      setConversationId(res.data.conversation_id);
      setMessages([]);
      setInput("");
      setMobileSidebar(false);

      await fetchConversations();
    } catch (error) {
      console.error("Failed to create conversation:", error);
    }
  };

  const loadConversation = async (id) => {
    try {
      setConversationId(id);
      setMessages([]);
      setMobileSidebar(false);

      const res = await axios.get(
        `${API}/conversations/${id}/messages`
      );

      setMessages(res.data);
    } catch (error) {
      console.error("Failed to load messages:", error);
    }
  };

  const sendMessage = async (text = input) => {
    if (!text.trim() || !conversationId || loading) return;

    const userMessage = text.trim();

    setInput("");

    setMessages((prev) => [
      ...prev,
      {
        role: "human",
        content: userMessage
      }
    ]);

    setLoading(true);

    try {
      const res = await axios.post(`${API}/chat`, {
        conversation_id: conversationId,
        message: userMessage
      });

      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          content: res.data.ai_response
        }
      ]);

      await fetchConversations();
    } catch (error) {
      console.error("Chat error:", error);

      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          content: "Sorry, something went wrong. Please try again."
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  useEffect(() => {
    fetchConversations();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  const suggestions = [
    {
      title: "Learn Python",
      description: "Explain Python concepts with examples.",
      prompt: "Teach me Python from beginner to advanced."
    },
    {
      title: "Explore GenAI",
      description: "Understand LLMs, RAG and AI agents.",
      prompt: "Explain Generative AI and how LLMs work."
    },
    {
      title: "Write code",
      description: "Help me build and debug applications.",
      prompt: "Help me build a FastAPI application with MongoDB."
    },
    {
      title: "System design",
      description: "Learn scalable backend architecture.",
      prompt: "Explain how to design a scalable chatbot system."
    }
  ];

  return (
    <div className="app-shell">

      {/* Mobile overlay */}
      {mobileSidebar && (
        <div
          className="mobile-overlay"
          onClick={() => setMobileSidebar(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={`sidebar ${!sidebarOpen ? "sidebar-hidden" : ""} ${mobileSidebar ? "mobile-open" : ""}`}>

        <div className="sidebar-top">

          <div className="brand">
            <div className="brand-icon">
              <Sparkles size={21} />
            </div>
            <span>Nova AI</span>
          </div>

          <button
            className="icon-button mobile-close"
            onClick={() => setMobileSidebar(false)}
          >
            <X size={19} />
          </button>

          <button
            className="new-chat-btn"
            onClick={createConversation}
          >
            <Plus size={19} />
            <span>New Chat</span>
          </button>

        </div>

        <div className="history-section">

          <p className="section-label">YOUR CONVERSATIONS</p>

          <div className="conversation-list">

            {conversations.map((chat) => (
              <button
                key={chat.id}
                className={`conversation-item ${
                  conversationId === chat.id ? "active" : ""
                }`}
                onClick={() => loadConversation(chat.id)}
              >
                <MessageSquare size={16} />
                <span>{chat.title}</span>
              </button>
            ))}

            {conversations.length === 0 && (
              <p className="no-history">
                Your conversations will appear here.
              </p>
            )}

          </div>

        </div>

        <div className="sidebar-bottom">
          <div className="profile-card">
            <div className="profile-avatar">U</div>
            <div className="profile-info">
              <strong>My Workspace</strong>
              <span>Personal AI Assistant</span>
            </div>
          </div>
        </div>

      </aside>

      {/* Main chat area */}
      <main className="main-content">

        {/* Header */}
        <header className="top-header">

          <div className="header-left">

            <button
              className="icon-button"
              onClick={() => {
                if (window.innerWidth <= 768) {
                  setMobileSidebar(!mobileSidebar);
                } else {
                  setSidebarOpen(!sidebarOpen);
                }
              }}
            >
              <Menu size={21} />
            </button>

            <div className="model-info">
              <span>Nova AI</span>
              <span className="model-badge">
                <span className="online-dot" />
                Llama 3.2
              </span>
            </div>

          </div>

          <div className="header-right">
            <div className="status-label">
              <span className="online-dot" />
              AI Online
            </div>
          </div>

        </header>

        {/* Messages */}
        <section className="chat-area">

          {messages.length === 0 ? (

            <div className="welcome-container">

              <div className="welcome-icon">
                <Sparkles size={30} />
              </div>

              <h1>
                What can I help you
                <span> with today?</span>
              </h1>

              <p className="welcome-description">
                Your intelligent AI assistant. Ask questions,
                explore ideas, write code, and learn something new.
              </p>

              <div className="suggestion-grid">

                {suggestions.map((item, index) => (
                  <button
                    className="suggestion-card"
                    key={index}
                    onClick={() => {
                      if (!conversationId) {
                        createConversation();
                        return;
                      }
                      sendMessage(item.prompt);
                    }}
                  >
                    <div className="suggestion-heading">
                      {item.title}
                      <span>↗</span>
                    </div>
                    <p>{item.description}</p>
                  </button>
                ))}

              </div>

              {!conversationId && (
                <p className="welcome-hint">
                  Start by creating a new conversation.
                </p>
              )}

            </div>

          ) : (

            <div className="messages-container">

              {messages.map((msg, index) => (

                <div
                  className={`message-row ${msg.role}`}
                  key={msg.id || index}
                >

                  <div className={`message-avatar ${msg.role}`}>
                    {msg.role === "human"
                      ? <User size={18} />
                      : <Bot size={19} />
                    }
                  </div>

                  <div className="message-content">

                    <div className="message-author">
                      {msg.role === "human" ? "You" : "Nova AI"}
                    </div>

                    <div className="message-text">
                      {msg.content}
                    </div>

                  </div>

                </div>

              ))}

              {loading && (
                <div className="message-row ai">

                  <div className="message-avatar ai">
                    <Bot size={19} />
                  </div>

                  <div className="message-content">
                    <div className="message-author">Nova AI</div>

                    <div className="typing-indicator">
                      <span />
                      <span />
                      <span />
                    </div>
                  </div>

                </div>
              )}

              <div ref={messagesEndRef} />

            </div>

          )}

        </section>

        {/* Input */}
        <footer className="chat-footer">

          <div className="input-wrapper">

            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Message Nova AI..."
              rows={1}
            />

            <button
              className="send-button"
              onClick={() => sendMessage()}
              disabled={!input.trim() || !conversationId || loading}
            >
              <Send size={19} />
            </button>

          </div>

          <p className="footer-note">
            Nova AI can make mistakes. Verify important information.
          </p>

        </footer>

      </main>

    </div>
  );
}

export default App;
