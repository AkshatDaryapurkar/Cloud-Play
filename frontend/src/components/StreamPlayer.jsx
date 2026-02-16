import React, { useEffect, useRef, useState } from 'react';
import {
    Maximize, Minimize, Volume2, VolumeX, Settings,
    X, Activity, Cpu, Database, Wifi, ShieldAlert, Share2, Check
} from 'lucide-react';
import { StreamSocket } from '../services/websocket';
import { api } from '../services/api';

const StreamPlayer = ({ session, onStop }) => {
    const [stats, setStats] = useState({
        fps: 0,
        latency_ms: 0,
        bitrate_mbps: 0,
        timestamp: null
    });
    const [vmStats, setVmStats] = useState({ cpu_percent: 0, ram_percent: 0 });
    const [isMuted, setIsMuted] = useState(false);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [showHUD, setShowHUD] = useState(true);
    const [isReady, setIsReady] = useState(false);
    const [inviteCopied, setInviteCopied] = useState(false);

    const streamContainerRef = useRef(null);
    const socketRef = useRef(null);

    useEffect(() => {
        // Initialize Web Socket for real-time stats
        socketRef.current = new StreamSocket(
            session.session_id,
            (data) => {
                if (data.type === 'stats') {
                    setStats(data);
                    // Auto-ready once we start getting stats
                    if (!isReady) setIsReady(true);
                }
            },
            (err) => console.error('Socket error:', err)
        );
        socketRef.current.connect();

        // Fetch initial VM health
        const fetchVMStats = async () => {
            try {
                const data = await api.sessions.getStats(session.session_id);
                setVmStats({ cpu_percent: data.vm_cpu_percent, ram_percent: data.vm_ram_percent });
            } catch (err) {
                console.error('Failed to fetch VM stats');
            }
        };
        fetchVMStats();
        const vmInterval = setInterval(fetchVMStats, 5000);

        return () => {
            if (socketRef.current) socketRef.current.disconnect();
            clearInterval(vmInterval);
        };
    }, [session.session_id]);

    const toggleFullscreen = () => {
        if (!document.fullscreenElement) {
            streamContainerRef.current.requestFullscreen().catch(err => {
                console.error(`Error attempting to enable full-screen mode: ${err.message}`);
            });
            setIsFullscreen(true);
        } else {
            document.exitFullscreen();
            setIsFullscreen(false);
        }
    };

    const handleShare = async () => {
        try {
            const data = await api.invites.create(session.session_id);
            // Construct full URL (use current origin)
            const fullUrl = `${window.location.origin}/join/${data.invite_token}`;
            await navigator.clipboard.writeText(fullUrl);
            setInviteCopied(true);
            setTimeout(() => setInviteCopied(false), 3000);
        } catch (err) {
            alert('Failed to generate invite link');
        }
    };

    return (
        <div ref={streamContainerRef} className="relative w-full h-screen bg-black overflow-hidden flex items-center justify-center">
            {/* Actual Stream Content (Iframe for Parsec/Moonlight or Video Tag for WebRTC) */}
            <div className="absolute inset-0 flex items-center justify-center">
                {session.stream_url ? (
                    <iframe
                        src={session.stream_url}
                        className={`w-full h-full border-0 transition-opacity duration-1000 ${isReady ? 'opacity-100' : 'opacity-0'}`}
                        allow="autoplay; microphone; camera; gamepad; fullscreen"
                    />
                ) : (
                    <div className="text-center animate-glow">
                        <ShieldAlert size={64} className="mx-auto mb-4 text-danger" />
                        <h2 className="text-2xl font-bold">Stream URL missing</h2>
                        <p className="text-gray-400">Failed to negotiate connection with VM.</p>
                    </div>
                )}
            </div>

            {/* Loading Overlay */}
            {!isReady && (
                <div className="absolute inset-0 bg-background/80 backdrop-blur-md z-50 flex flex-col items-center justify-center animate-fade-in">
                    <div className="relative w-24 h-24 mb-6">
                        <div className="absolute inset-0 border-4 border-primary/20 rounded-full" />
                        <div className="absolute inset-0 border-4 border-primary border-t-transparent rounded-full animate-spin" />
                        <div className="absolute inset-0 flex items-center justify-center">
                            <Activity className="text-primary" size={32} />
                        </div>
                    </div>
                    <h2 className="text-2xl font-extrabold tracking-tight mb-2 uppercase text-white">Connecting to Instance...</h2>
                    <p className="text-gray-400 max-w-md text-center">Handshaking with game server at <code className="text-primary">{session.vm_ip}</code></p>
                </div>
            )}

            {/* HUD: Real-time Metrics Overlay */}
            {showHUD && (
                <div className="absolute top-6 left-6 flex flex-col gap-3 z-30">
                    <div className="glass-card bg-black/60 backdrop-blur-md px-4 py-3 border-white/10 flex items-center gap-6">
                        <div className="flex flex-col">
                            <span className="text-[10px] uppercase font-bold text-gray-400 tracking-widest mb-0.5 text-white/50">Bitrate</span>
                            <div className="flex items-baseline gap-1 text-white">
                                <Wifi size={14} className="text-blue-400" />
                                <span className="text-lg font-mono font-bold text-blue-400">{stats.bitrate_mbps.toFixed(1)}</span>
                                <span className="text-xs text-blue-400/60 uppercase">mbps</span>
                            </div>
                        </div>

                        <div className="w-px h-8 bg-white/10" />

                        <div className="flex flex-col text-white">
                            <span className="text-[10px] uppercase font-bold text-gray-400 tracking-widest mb-0.5 text-white/50">Latency</span>
                            <div className="flex items-baseline gap-1">
                                <Activity size={14} className="text-accent" />
                                <span className="text-lg font-mono font-bold text-accent">{Math.round(stats.latency_ms)}</span>
                                <span className="text-xs text-accent/60 uppercase">ms</span>
                            </div>
                        </div>

                        <div className="w-px h-8 bg-white/10" />

                        <div className="flex flex-col text-right text-white">
                            <span className="text-[10px] uppercase font-bold text-gray-400 tracking-widest mb-0.5 text-white/50">Performance</span>
                            <div className="flex items-baseline gap-1">
                                <span className="text-lg font-mono font-bold text-success">{Math.round(stats.fps)}</span>
                                <span className="text-xs text-success/60 uppercase font-bold">fps</span>
                            </div>
                        </div>
                    </div>

                    {/* VM Resource Monitor */}
                    <div className="glass-card bg-black/60 backdrop-blur-md px-4 py-3 border-white/10 flex items-center gap-6 animate-slide-up text-white">
                        <div className="flex items-center gap-3">
                            <Cpu size={14} className="text-gray-400" />
                            <div className="w-20 h-1.5 bg-white/5 rounded-full overflow-hidden">
                                <div className="h-full bg-primary" style={{ width: `${vmStats.cpu_percent}%` }} />
                            </div>
                            <span className="text-[10px] font-mono text-gray-300">{Math.round(vmStats.cpu_percent)}%</span>
                        </div>
                        <div className="flex items-center gap-3">
                            <Database size={14} className="text-gray-400" />
                            <div className="w-20 h-1.5 bg-white/5 rounded-full overflow-hidden">
                                <div className="h-full bg-success" style={{ width: `${vmStats.ram_percent}%` }} />
                            </div>
                            <span className="text-[10px] font-mono text-gray-300">{Math.round(vmStats.ram_percent)}%</span>
                        </div>
                    </div>
                </div>
            )}

            {/* Control Bar Overlay */}
            <div className="absolute inset-x-0 bottom-0 p-6 bg-gradient-to-t from-black/80 to-transparent flex justify-between items-end opacity-0 hover:opacity-100 transition-opacity duration-300 z-40">
                <div className="flex items-center gap-4 text-white">
                    <div className="flex items-center gap-3 p-1.5 glass-card backdrop-blur-md bg-black/40 px-4">
                        <div className="w-2 h-2 rounded-full bg-success animate-pulse" />
                        <span className="text-xs font-bold uppercase tracking-widest text-gray-300">
                            LIVE <span className="text-white/40 mx-2">|</span> {session.game_name}
                        </span>
                    </div>

                    <button
                        onClick={() => setShowHUD(!showHUD)}
                        className={`p-3 rounded-xl transition-all ${showHUD ? 'bg-primary text-white' : 'glass-button'}`}
                    >
                        <Settings size={20} />
                    </button>

                    <button
                        onClick={handleShare}
                        className={`p-3 rounded-xl transition-all flex items-center gap-2 ${inviteCopied ? 'bg-success text-white' : 'glass-button text-white'}`}
                    >
                        {inviteCopied ? <Check size={20} /> : <Share2 size={20} />}
                        <span className="text-xs font-bold uppercase tracking-tighter">
                            {inviteCopied ? 'Link Copied!' : 'Share Invite'}
                        </span>
                    </button>
                </div>

                <div className="flex gap-2.5">
                    <button
                        onClick={() => setIsMuted(!isMuted)}
                        className="p-3 glass-button rounded-xl text-white"
                    >
                        {isMuted ? <VolumeX size={20} /> : <Volume2 size={20} />}
                    </button>

                    <button
                        onClick={toggleFullscreen}
                        className="p-3 glass-button rounded-xl text-white"
                    >
                        {isFullscreen ? <Minimize size={20} /> : <Maximize size={20} />}
                    </button>

                    <button
                        onClick={onStop}
                        className="p-3 bg-danger hover:bg-danger/80 text-white rounded-xl shadow-lg shadow-danger/20 transition-all active:scale-95"
                        title="End Session"
                    >
                        <X size={20} strokeWidth={3} />
                    </button>
                </div>
            </div>
        </div>
    );
};

export default StreamPlayer;
