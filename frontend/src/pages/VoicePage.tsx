import { useState, useRef, useCallback, useEffect } from 'react';
import { Card, Button, Tag } from 'antd';
import { Phone, PhoneOff } from 'lucide-react';

type CallStatus = 'idle' | 'connecting' | 'listening' | 'thinking' | 'speaking' | 'ended';

export function VoicePage() {
  const [status, setStatus] = useState<CallStatus>('idle');
  const [transcript, setTranscript] = useState('');
  const [messages, setMessages] = useState<Array<{ role: string; content: string }>>([]);
  const [error, setError] = useState('');

  const wsRef = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);
  const isSpeakingRef = useRef(false);
  const isRunningRef = useRef(false);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  const appendMessage = useCallback((role: string, content: string) => {
    setMessages((prev) => [...prev, { role, content }]);
  }, []);

  const scrollToBottom = () => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  };

  const stopMic = useCallback(() => {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch { /* ignore */ }
    }
  }, []);

  const startMic = useCallback(() => {
    if (!isRunningRef.current || isSpeakingRef.current) return;
    setStatus('listening');
    try { recognitionRef.current?.start(); } catch { /* already started */ }
  }, []);

  const onUserText = useCallback((text: string) => {
    if (!text || !isRunningRef.current) return;
    appendMessage('user', text);
    scrollToBottom();
    stopMic();
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      setStatus('thinking');
      wsRef.current.send(JSON.stringify({ type: 'audio', text }));
    }
  }, [appendMessage, stopMic]);

  // 初始化语音识别（只创建一次，复用）
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'zh-CN';

    recognition.onstart = () => { };

    recognition.onresult = (event: any) => {
      let interim = '';
      let final = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript;
        if (event.results[i].isFinal) final += t;
        else interim += t;
      }
      if (interim) setTranscript(interim);
      if (final && !isSpeakingRef.current) {
        setTranscript('');
        onUserTextRef.current(final.trim());
      }
    };

    recognition.onerror = (event: any) => {
      if (event.error !== 'no-speech' && event.error !== 'aborted') {
        setError(`语音识别错误: ${event.error}`);
      }
    };

    recognition.onend = () => {
      if (isRunningRef.current && !isSpeakingRef.current) {
        setTimeout(() => { startMicRef.current(); }, 300);
      }
    };

    recognitionRef.current = recognition;

    return () => { try { recognition.stop(); } catch { } };
  }, []);

  const onUserTextRef = useRef(onUserText);
  const startMicRef = useRef(startMic);
  useEffect(() => {
    onUserTextRef.current = onUserText;
    startMicRef.current = startMic;
  }, [onUserText, startMic]);

  const handleEndCall = useCallback(() => {
    isRunningRef.current = false;
    if (wsRef.current) {
      try { wsRef.current.send(JSON.stringify({ type: 'stop' })); } catch { /* */ }
      try { wsRef.current.close(); } catch { /* */ }
      wsRef.current = null;
    }
    stopMic();
    isSpeakingRef.current = false;
    setStatus('ended');
  }, [stopMic]);

  const playAudio = useCallback((b64: string) => {
    isSpeakingRef.current = true;
    stopMic();
    setStatus('speaking');

    const byteChars = atob(b64);
    const byteArrays = [];
    for (let i = 0; i < byteChars.length; i++) {
      byteArrays.push(byteChars.charCodeAt(i));
    }
    const blob = new Blob([new Uint8Array(byteArrays)], { type: 'audio/wav' });
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);

    const cleanup = () => {
      URL.revokeObjectURL(url);
      isSpeakingRef.current = false;
      if (isRunningRef.current) {
        setTimeout(() => { startMic(); }, 600);
      }
    };

    audio.onended = cleanup;
    audio.onerror = cleanup;
    audio.play().catch(cleanup);
  }, [stopMic, startMic]);

  const speakText = useCallback((text: string) => {
    isSpeakingRef.current = true;
    stopMic();
    setStatus('speaking');

    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = 'zh-CN';
      u.rate = 1;
      const cleanup = () => {
        isSpeakingRef.current = false;
        if (isRunningRef.current) {
          setTimeout(() => { startMic(); }, 600);
        }
      };
      u.onend = cleanup;
      u.onerror = cleanup;
      window.speechSynthesis.speak(u);
    } else {
      isSpeakingRef.current = false;
      if (isRunningRef.current) {
        setTimeout(() => { startMic(); }, 600);
      }
    }
  }, [stopMic, startMic]);

  const startCall = useCallback(() => {
    setMessages([]);
    setError('');
    setTranscript('');
    setStatus('connecting');
    isRunningRef.current = true;
    isSpeakingRef.current = false;

    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/v1/voice/ws_voice_chat`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ type: 'start' }));
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        switch (data.type) {
          case 'connect':
            break;
          case 'status':
            if (data.status === 'listening') {
              // 麦克风重启由 audio.onended / speech.onend 处理
              // 不在这里重启，避免音频播放时麦克风开启
            } else if (data.status === 'thinking') {
              stopMic();
              setStatus('thinking');
            } else if (data.status === 'speaking') {
              stopMic();
              isSpeakingRef.current = true;
              setStatus('speaking');
            } else if (data.status === 'ended') {
              handleEndCall();
            }
            break;
          case 'response':
            appendMessage('assistant', data.text || '');
            scrollToBottom();
            break;
          case 'tts':
            playAudio(data.audio);
            break;
          case 'tts_fallback':
            speakText(data.text || '');
            break;
          case 'end':
            handleEndCall();
            break;
          case 'error':
            setError(data.message || '发生错误');
            break;
        }
      } catch { /* parse error */ }
    };

    ws.onerror = () => {
      setError('连接失败');
      isRunningRef.current = false;
      setStatus('idle');
    };

    ws.onclose = () => {
      isRunningRef.current = false;
      stopMic();
      setStatus('idle');
    };
  }, [appendMessage, startMic, stopMic, playAudio, speakText, handleEndCall]);

  const getStatusColor = () => {
    switch (status) {
      case 'connecting': return 'blue';
      case 'listening': return 'green';
      case 'thinking': return 'orange';
      case 'speaking': return 'purple';
      default: return 'default';
    }
  };

  const getStatusText = () => {
    switch (status) {
      case 'idle': return '等待开始';
      case 'connecting': return '连接中...';
      case 'listening': return '正在聆听';
      case 'thinking': return '正在思考';
      case 'speaking': return '正在说话';
      case 'ended': return '通话已结束';
      default: return '等待';
    }
  };

  return (
    <div className="h-full p-6 flex flex-col">
      <div className="max-w-3xl w-full mx-auto flex flex-col flex-1">
        <div className="text-center mb-4">
          <h2 className="text-xl font-semibold text-gray-800 mb-2">豆包AI语音电话</h2>
          <Tag color={getStatusColor()} className="text-sm px-3 py-1">
            {getStatusText()}
          </Tag>
          {error && <div className="mt-2 text-red-500 text-sm">{error}</div>}
        </div>

        {transcript && (
          <Card size="small" className="mb-3 bg-yellow-50 border-yellow-200 flex-shrink-0">
            <div className="text-sm text-gray-700">{transcript}</div>
          </Card>
        )}

        <div className="flex-1 min-h-0">
          <Card
            size="small"
            classNames={{ body: 'h-full overflow-y-auto' }}
            styles={{ body: { maxHeight: 'calc(100vh - 340px)' } }}
          >
            <div ref={chatContainerRef} className="h-full overflow-y-auto">
              {messages.length === 0 ? (
                <div className="text-center text-gray-400 py-8">点击"开始通话"开始语音对话</div>
              ) : (
                <div className="space-y-3">
                  {messages.map((msg, idx) => (
                    <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs flex-shrink-0 mx-2"
                        style={msg.role === 'user' ? { background: '#667eea', color: 'white' } : { background: '#764ba2', color: 'white' }}>
                        {msg.role === 'user' ? '你' : 'AI'}
                      </div>
                      <div
                        className={`max-w-[70%] rounded-2xl px-4 py-2 ${msg.role === 'user' ? 'bg-purple-600 text-white' : 'bg-white text-gray-800 shadow-sm'}`}
                      >
                        <div className="text-sm">{msg.content}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </Card>
        </div>

        <div className="flex justify-center gap-4 mt-4 pb-4">
          {status === 'idle' || status === 'ended' ? (
            <Button
              type="primary"
              size="large"
              icon={<Phone size={18} />}
              onClick={startCall}
              className="h-12 px-8 rounded-full !bg-gradient-to-r !from-purple-500 !to-purple-700 border-none hover:shadow-lg"
            >
              开始通话
            </Button>
          ) : (
            <Button
              size="large"
              danger
              icon={<PhoneOff size={18} />}
              onClick={handleEndCall}
              className="h-12 px-8 rounded-full"
            >
              结束通话
            </Button>
          )}
        </div>

        {status === 'listening' && (
          <div className="flex justify-center pb-2">
            <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse" />
          </div>
        )}
      </div>
    </div>
  );
}
