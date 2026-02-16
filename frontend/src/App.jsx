import React, { useState, useEffect } from 'react';
import {
    Home, Gamepad2, LayoutDashboard, Settings,
    LogOut, User as UserIcon, Bell, Database, Server
} from 'lucide-react';
import GameLibrary from './components/GameLibrary';
import StreamPlayer from './components/StreamPlayer';
import Dashboard from './components/Dashboard';
import QueueManager from './components/QueueManager';
import InviteLanding from './components/InviteLanding';
import { api } from './services/api';

const App = () => {
    const [view, setView] = useState('library'); // 'library', 'dashboard', 'player'
    const [user, setUser] = useState(null);
    const [activeSession, setActiveSession] = useState(null);
    const [targetGame, setTargetGame] = useState(null);
    const [isAuth, setIsAuth] = useState(false);
    const [isLoggingIn, setIsLoggingIn] = useState(false);
    const [joinToken, setJoinToken] = useState(null);

    useEffect(() => {
        // Detect join links from URL: /join/TOKEN
        const path = window.location.pathname;
        if (path.startsWith('/join/')) {
            const token = path.split('/join/')[1];
            if (token) setJoinToken(token);
        }

        const savedUser = localStorage.getItem('user');
        if (savedUser) {
            setUser(JSON.parse(savedUser));
            setIsAuth(true);
        }
    }, []);

    const handleLogin = async (e) => {
        e.preventDefault();
        setIsLoggingIn(true);
        try {
            const userData = await api.auth.login('demo', 'demo123');
            setUser(userData);
            setIsAuth(true);
        } catch (err) {
            alert('Login failed. Ensure backend is running.');
        } finally {
            setIsLoggingIn(false);
        }
    };

    const handleLogout = () => {
        api.auth.logout();
        setUser(null);
        setIsAuth(false);
        setView('library');
    };

    const handleStartGame = async (game) => {
        if (!isAuth) {
            alert('Please login to start playing.');
            return;
        }

        setTargetGame(game);
        try {
            const session = await api.sessions.start(game.id, 'high');
            setActiveSession(session);
            if (session.status === 'ready') {
                setView('player');
            }
        } catch (err) {
            alert(`Error starting session: ${err.message}`);
        }
    };

    const handleEndSession = async () => {
        if (!activeSession) return;
        try {
            await api.sessions.stop(activeSession.session_id);
            setActiveSession(null);
            setTargetGame(null);
            setView('dashboard');
        } catch (err) {
            console.error('Failed to end session cleanly');
            setActiveSession(null);
            setTargetGame(null);
            setView('dashboard');
        }
    };

    const handleJoinInvite = (session) => {
        setActiveSession(session);
        setJoinToken(null);
        setView('player');
        // Clear URL without reload
        window.history.pushState({}, '', '/');
    };

    if (joinToken) {
        return <InviteLanding token={joinToken} onJoin={handleJoinInvite} />;
    }

    if (!isAuth) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center p-6 relative overflow-hidden">
                <div className="bg-mesh" />
                <div className="glass-card max-w-md w-full p-10 animate-slide-up relative z-10">
                    <div className="flex items-center gap-3 mb-8">
                        <div className="w-12 h-12 bg-primary rounded-xl flex items-center justify-center shadow-lg shadow-primary/20">
                            <Gamepad2 className="text-white" size={28} />
                        </div>
                        <h1 className="text-2xl font-black tracking-tighter">CLOUD <span className="text-primary italic">GAMING</span></h1>
                    </div>

                    <h2 className="text-xl font-bold mb-2">Welcome Back</h2>
                    <p className="text-gray-400 text-sm mb-8">Enter your credentials to access your cloud gaming library.</p>

                    <form onSubmit={handleLogin} className="space-y-5">
                        <div className="space-y-1.5 text-sm font-semibold">
                            <label className="text-gray-400">Username</label>
                            <input type="text" defaultValue="demo" className="input-field w-full" required />
                        </div>
                        <div className="space-y-1.5 text-sm font-semibold">
                            <label className="text-gray-400">Password</label>
                            <input type="password" defaultValue="demo123" className="input-field w-full" required />
                        </div>

                        <button
                            type="submit"
                            disabled={isLoggingIn}
                            className="btn-primary w-full py-4 text-lg mt-4 flex items-center justify-center gap-2"
                        >
                            {isLoggingIn ? <Loader2 className="animate-spin" /> : 'Log In'}
                        </button>
                    </form>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-background text-gray-100 flex overflow-hidden">
            <div className="bg-mesh" />

            <aside className="w-72 border-r border-white/5 bg-surface/30 backdrop-blur-3xl p-6 flex flex-col z-50">
                <div className="flex items-center gap-3 mb-10 px-2">
                    <div className="w-10 h-10 bg-primary rounded-lg flex items-center justify-center">
                        <Gamepad2 className="text-white" size={24} />
                    </div>
                    <h1 className="text-lg font-black tracking-tighter">CLOUD <span className="text-primary italic">PLAY</span></h1>
                </div>

                <nav className="flex-grow space-y-2">
                    <NavItem
                        icon={<Home size={20} />}
                        label="Library"
                        active={view === 'library'}
                        onClick={() => setView('library')}
                    />
                    <NavItem
                        icon={<LayoutDashboard size={20} />}
                        label="Dashboard"
                        active={view === 'dashboard'}
                        onClick={() => setView('dashboard')}
                    />
                </nav>

                <div className="mt-auto space-y-6">
                    <div className="flex items-center justify-between px-2">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-surface border border-white/10 overflow-hidden flex items-center justify-center">
                                <UserIcon size={20} className="text-gray-500" />
                            </div>
                            <div className="text-left">
                                <p className="text-sm font-bold truncate w-24">{user?.display_name || user?.username}</p>
                            </div>
                        </div>
                        <button
                            onClick={handleLogout}
                            className="p-2 text-gray-500 hover:text-danger transition-colors hover:bg-danger/10 rounded-lg"
                        >
                            <LogOut size={20} />
                        </button>
                    </div>
                </div>
            </aside>

            <main className="flex-grow relative overflow-y-auto">
                <header className="sticky top-0 inset-x-0 h-20 border-b border-white/5 bg-background/50 backdrop-blur-md z-40 px-8 flex items-center justify-between">
                    <h2 className="text-xl font-bold capitalize">{view}</h2>
                    <div className="flex items-center gap-4">
                        <button className="p-2.5 glass-button rounded-xl relative">
                            <Bell size={20} />
                            <span className="absolute top-2 right-2 w-2 h-2 bg-primary rounded-full border-2 border-background" />
                        </button>
                    </div>
                </header>

                <div className="relative">
                    {view === 'library' && <GameLibrary onPlay={handleStartGame} />}
                    {view === 'dashboard' && <Dashboard onStartSessions={() => setView('library')} />}
                    {view === 'player' && activeSession && (
                        <StreamPlayer session={activeSession} onStop={handleEndSession} />
                    )}

                    {activeSession?.status === 'queued' && (
                        <QueueManager
                            session={activeSession}
                            game={targetGame}
                            onCancel={() => { setActiveSession(null); setView('library'); }}
                        />
                    )}
                </div>
            </main>
        </div>
    );
};

const NavItem = ({ icon, label, active, onClick }) => (
    <button
        onClick={onClick}
        className={`w-full flex items-center gap-4 px-4 py-3 rounded-xl font-bold transition-all text-sm ${active
            ? 'bg-primary text-white shadow-lg shadow-primary/20'
            : 'text-gray-500 hover:text-white hover:bg-white/5'
            }`}
    >
        <span className={active ? 'scale-110' : ''}>{icon}</span>
        {label}
    </button>
);

const Loader2 = ({ className }) => (
    <svg
        className={`animate-spin ${className}`}
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        width="20"
        height="20"
    >
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
);

export default App;
