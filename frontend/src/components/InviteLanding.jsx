import React, { useEffect, useState } from 'react';
import { Share2, Loader2, AlertCircle, Gamepad2, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';

const InviteLanding = ({ token, onJoin }) => {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [sessionData, setSessionData] = useState(null);

    useEffect(() => {
        const verify = async () => {
            try {
                const data = await api.invites.verify(token);
                setSessionData(data);
                setLoading(false);
            } catch (err) {
                setError(err.message || 'Invite has expired or is invalid.');
                setLoading(false);
            }
        };
        verify();
    }, [token]);

    if (loading) {
        return (
            <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6">
                <div className="bg-mesh" />
                <Loader2 className="text-primary animate-spin mb-4" size={48} />
                <h2 className="text-xl font-bold">Verifying Invite...</h2>
            </div>
        );
    }

    if (error) {
        return (
            <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6 text-center">
                <div className="bg-mesh" />
                <div className="glass-card max-w-md p-8 animate-shake">
                    <AlertCircle className="text-danger mx-auto mb-4" size={64} />
                    <h2 className="text-2xl font-black mb-2 uppercase italic text-danger">Invalid Invite</h2>
                    <p className="text-gray-400 mb-6">{error}</p>
                    <button
                        onClick={() => window.location.href = '/'}
                        className="btn-primary w-full"
                    >
                        Return Home
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-background flex items-center justify-center p-6 relative overflow-hidden">
            <div className="bg-mesh" />

            <div className="glass-card max-w-lg w-full p-10 text-center relative z-10 animate-slide-up">
                <div className="w-20 h-20 bg-primary/20 rounded-3xl flex items-center justify-center mx-auto mb-8 shadow-xl">
                    <Gamepad2 className="text-primary" size={40} />
                </div>

                <h1 className="text-4xl font-black tracking-tight mb-2 uppercase italic">
                    Ready to <span className="text-primary">Play?</span>
                </h1>
                <p className="text-gray-400 mb-8 font-medium">
                    You've been invited to play <span className="text-white font-bold">{sessionData.game_name}</span> remotely.
                </p>

                <div className="flex flex-col gap-4 mb-10">
                    <div className="bg-white/5 rounded-2xl p-6 border border-white/5 flex items-center justify-between">
                        <div className="text-left">
                            <p className="text-[10px] uppercase font-bold text-gray-500 tracking-widest mb-1">Status</p>
                            <div className="flex items-center gap-2">
                                <div className="w-2 h-2 bg-success rounded-full animate-pulse" />
                                <span className="text-lg font-bold">Session Live</span>
                            </div>
                        </div>
                        <ShieldCheck className="text-success" size={32} />
                    </div>
                </div>

                <div className="space-y-4">
                    <button
                        onClick={() => onJoin(sessionData)}
                        className="btn-primary w-full py-5 text-xl font-black tracking-tighter shadow-primary/30"
                    >
                        JOIN GAME NOW
                    </button>
                    <p className="text-xs text-gray-500 font-bold uppercase tracking-widest">
                        Guest Access Only • No account setup required
                    </p>
                </div>
            </div>
        </div>
    );
};

export default InviteLanding;
