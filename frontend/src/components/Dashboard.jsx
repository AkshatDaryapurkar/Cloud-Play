import React, { useState, useEffect } from 'react';
import {
    Gamepad2, Clock, History, TrendingUp, User,
    ChevronRight, Play, Server, HardDrive
} from 'lucide-react';
import { api } from '../services/api';

const Dashboard = ({ onStartSessions }) => {
    const [profile, setProfile] = useState(null);
    const [history, setHistory] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchDashboardData = async () => {
            try {
                const [profileData, historyData] = await Promise.all([
                    api.auth.getProfile(),
                    api.sessions.getHistory()
                ]);
                setProfile(profileData);
                setHistory(historyData.sessions);
                setLoading(false);
            } catch (err) {
                console.error('Failed to load dashboard:', err);
            }
        };
        fetchDashboardData();
    }, []);

    if (loading) return (
        <div className="p-8 max-w-6xl mx-auto space-y-8 animate-pulse">
            <div className="h-32 glass-card bg-white/5" />
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="h-40 glass-card bg-white/5" />
                <div className="h-40 glass-card bg-white/5" />
                <div className="h-40 glass-card bg-white/5" />
            </div>
            <div className="h-64 glass-card bg-white/5" />
        </div>
    );

    return (
        <div className="p-8 max-w-6xl mx-auto space-y-8 animate-fade-in">
            {/* Profile Header */}
            <section className="glass-card p-8 flex flex-col md:flex-row items-center gap-8 relative overflow-hidden group">
                <div className="absolute top-0 right-0 p-12 bg-primary/10 rounded-full -translate-y-1/2 translate-x-1/2 blur-3xl group-hover:bg-primary/20 transition-colors" />

                <div className="relative">
                    <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-primary to-accent p-1 shadow-xl">
                        <div className="w-full h-full rounded-[20px] bg-background border border-white/10 flex items-center justify-center overflow-hidden">
                            {profile?.avatar_url ? (
                                <img src={profile.avatar_url} alt="Avatar" className="w-full h-full object-cover" />
                            ) : (
                                <User size={40} className="text-gray-400" />
                            )}
                        </div>
                    </div>
                    <div className="absolute -bottom-1 -right-1 w-6 h-6 bg-success border-4 border-background rounded-full" />
                </div>

                <div className="flex-grow text-center md:text-left z-10">
                    <div className="flex items-center justify-center md:justify-start gap-3 mb-1">
                        <h2 className="text-3xl font-extrabold">{profile?.display_name || profile?.username}</h2>
                        {profile?.is_admin && <span className="badge bg-accent/20 text-accent border border-accent/20">Admin</span>}
                    </div>
                    <p className="text-gray-400 mb-4 font-medium">{profile?.email}</p>
                    <div className="flex flex-wrap justify-center md:justify-start gap-4">
                        <div className="flex items-center gap-2 px-3 py-1 glass-button rounded-lg text-sm text-gray-300">
                            <Clock size={16} className="text-primary" />
                            <span>{profile?.total_playtime_minutes} min Total</span>
                        </div>
                    </div>
                </div>

                <button
                    onClick={onStartSessions}
                    className="btn-primary flex items-center gap-2 h-fit"
                >
                    <Gamepad2 size={20} />
                    <span>Launch Game</span>
                </button>
            </section>

            {/* Quick Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <StatCard
                    icon={<History size={24} className="text-primary" />}
                    label="Last Session"
                    value={history[0]?.game_name || "None"}
                    sub={history[0] ? `${history[0].duration_minutes}m duration` : "No activity"}
                />
                <StatCard
                    icon={<Server className="text-blue-400" />}
                    label="Current Status"
                    value={history[0]?.status === 'streaming' ? 'Active Session' : 'Idle'}
                    sub={history[0]?.status === 'streaming' ? `Playing ${history[0].game_name}` : 'No active stream'}
                />
            </div>

            {/* Recent Activity */}
            <section className="glass-card">
                <div className="p-6 border-b border-white/5 flex items-center justify-between">
                    <h3 className="text-xl font-bold flex items-center gap-2">
                        <History size={20} className="text-primary" />
                        Session History
                    </h3>
                    <button className="text-primary hover:text-white transition-colors text-sm font-semibold flex items-center gap-1">
                        View All <ChevronRight size={16} />
                    </button>
                </div>

                <div className="overflow-x-auto">
                    {history.length > 0 ? (
                        <table className="w-full">
                            <thead>
                                <tr className="text-left text-xs uppercase tracking-widest text-gray-400 font-bold bg-white/2">
                                    <th className="px-6 py-4">Title</th>
                                    <th className="px-6 py-4">Date</th>
                                    <th className="px-6 py-4">Duration</th>
                                    <th className="px-6 py-4">Status</th>
                                    <th className="px-6 py-4 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-white/5">
                                {history.map((session, i) => (
                                    <tr key={session.id} className="hover:bg-white/5 transition-colors group">
                                        <td className="px-6 py-4">
                                            <div className="flex items-center gap-3">
                                                <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                                                    <Gamepad2 size={18} className="text-primary" />
                                                </div>
                                                <span className="font-bold">{session.game_name}</span>
                                            </div>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-gray-400">
                                            {new Date(session.created_at).toLocaleDateString()}
                                        </td>
                                        <td className="px-6 py-4 text-sm font-mono text-gray-300">
                                            {session.duration_minutes}m
                                        </td>
                                        <td className="px-6 py-4">
                                            <span className={`badge ${session.status === 'ended' ? 'bg-gray-400/10 text-gray-400' : 'bg-success/10 text-success'
                                                }`}>
                                                {session.status}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 text-right">
                                            <button className="p-2 glass-button rounded-lg text-gray-400 hover:text-primary">
                                                <Play size={16} />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    ) : (
                        <div className="p-12 text-center text-gray-500">
                            No sessions found. Start playing to see your history here!
                        </div>
                    )}
                </div>
            </section>
        </div>
    );
};

const StatCard = ({ icon, label, value, sub }) => (
    <div className="glass-card p-6 border-white/5 group hover:border-white/10 transition-colors">
        <div className="w-12 h-12 rounded-2xl bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
            {icon}
        </div>
        <p className="text-xs font-bold uppercase tracking-widest text-gray-500 mb-1">{label}</p>
        <h4 className="text-2xl font-black mb-1">{value}</h4>
        <p className="text-xs text-gray-400">{sub}</p>
    </div>
);

export default Dashboard;
