import React, { useState, useEffect, useRef } from 'react';
import Draggable from 'react-draggable';

const Block = ({ block, position }) => {
  return (
    <Draggable defaultPosition={position}>
      <div className="block">
        <div className="block-header">{block.metadata.title}</div>
        <div className="block-content">
          <p><strong>Type:</strong> {block.type}</p>
          <pre>{JSON.stringify(block.content, null, 2)}</pre>
        </div>
      </div>
    </Draggable>
  );
};


function App() {
  const [intent, setIntent] = useState('');
  const [blocks, setBlocks] = useState([]);
  const [error, setError] = useState(null);
  
  const [agentMessages, setAgentMessages] = useState([]);
  const [isAgentsRunning, setIsAgentsRunning] = useState(false);
  const socketRef = useRef(null);
  const conversationEndRef = useRef(null);

  useEffect(() => {
    // Scroll to the bottom of the conversation panel
    conversationEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [agentMessages]);

  const handleStartAgents = () => {
    if (blocks.length === 0) {
      setError("Please decompose an intent first to generate blocks.");
      return;
    }
    
    setIsAgentsRunning(true);
    setAgentMessages([]);
    setError(null);

    socketRef.current = new WebSocket('ws://localhost:8000/ws/start-conversation');

    socketRef.current.onopen = () => {
      console.log("WebSocket connection established.");
      // Send the blocks to the backend to start the conversation
      socketRef.current.send(JSON.stringify(blocks));
    };

    socketRef.current.onmessage = (event) => {
      setAgentMessages(prevMessages => [...prevMessages, event.data]);
    };

    socketRef.current.onclose = () => {
      console.log("WebSocket connection closed.");
      setIsAgentsRunning(false);
    };

    socketRef.current.onerror = (err) => {
      console.error("WebSocket error:", err);
      setError("Failed to connect to the agent team. Is the backend server running?");
      setIsAgentsRunning(false);
    };
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setBlocks([]);
    setAgentMessages([]);
    
    try {
      const response = await fetch('http://localhost:8000/parse-intent', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ intent }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setBlocks(data.blocks);
    } catch (err) {
      setError(`Failed to fetch blocks: ${err.message}`);
      console.error(err);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>IMAGINATION CANVAS</h1>
        <form onSubmit={handleSubmit} className="intent-form">
          <input
            type="text"
            value={intent}
            onChange={(e) => setIntent(e.target.value)}
            placeholder="Enter your intent (e.g., 'help me build a business')"
          />
          <button type="submit">Decompose</button>
        </form>
         <button 
          onClick={handleStartAgents} 
          disabled={blocks.length === 0 || isAgentsRunning}
          className="agent-start-button"
        >
          {isAgentsRunning ? 'Agents are Working...' : 'Start Agent Team'}
        </button>
        {error && <p className="error-message">{error}</p>}
      </header>
      <div className="main-content">
        <main className="canvas">
          {blocks.map((block, index) => (
             <Block 
               key={block.id} 
               block={block}
               position={{ x: (index % 4) * 220, y: Math.floor(index / 4) * 220 }} 
             />
          ))}
        </main>
        {agentMessages.length > 0 && (
          <aside className="conversation-panel">
            <h2>Agent Conversation</h2>
            <pre className="conversation-log">
              {agentMessages.join('')}
              <div ref={conversationEndRef} />
            </pre>
          </aside>
        )}
      </div>
    </div>
  );
}

export default App;
