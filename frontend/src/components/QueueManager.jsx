import React from 'react';
import { Clock, Loader2, AlertCircle, Play, X, ShieldCheck } from 'lucide-react';

const QueueManager = ({ session, game, onCancel }) => {
    if (!session) return null;

    const position = session.queue_position || 1;
    const waitTime = session.estimated_wait || position * 2;
    const progress = Math.max(5, 100 - (position * 10));

    return (
        <div className="fixed inset-0 bg-background/90 backdrop-blur-2xl z-[100] flex items-center justify-center p-6 animate-fade-in">
            {/* Decorative Background Elements */}
            <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/10 rounded-full blur-[120px] animate-pulse-slow" />
            <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-accent/5 rounded-full blur-[120px] animate-pulse-slow" />

            <div className="glass-card max-w-lg w-full p-10 text-center relative overflow-hidden">
                <div className="absolute top-0 inset-x-0 h-1.5 bg-white/5">
                    <div
                        className="h-full bg-primary transition-all duration-1000 ease-out"
                        style={{ width: `${progress}%` }}
                    />
                </div>

                <button
                    onClick={onCancel}
                    className="absolute top-4 right-4 p-2 glass-button rounded-full text-gray-500 hover:text-white"
                >
                    <X size={18} />
                </button>

                <div className="relative inline-block mb-8">
                    <div className="w-24 h-24 rounded-3xl bg-surface border border-white/5 flex items-center justify-center shadow-2xl">
                        <Loader2 size={48} className="text-primary animate-spin" />
                    </div>
                    <div className="absolute -bottom-2 -right-2 bg-accent text-black font-black px-3 py-1 rounded-lg text-sm shadow-xl animate-bounce">
                        #{position}
                    </div>
                </div>

                <h2 className="text-3xl font-black mb-2 tracking-tight">IN THE <span className="text-primary">QUEUE</span></h2>
                <p className="text-gray-400 mb-8 font-medium">
                    Preparing a dedicated high-end VM for <span className="text-white font-bold">{game?.name || 'your game'}</span>.
                    Please don't close this window.
                </p>

                <div className="grid grid-cols-2 gap-4 mb-10">
                    <div className="bg-white/5 rounded-2xl p-4 border border-white/5">
                        <Clock className="text-accent mx-auto mb-2" size={20} />
                        <p className="text-[10px] uppercase font-bold text-gray-500 tracking-widest mb-1">Est. Wait</p>
                        <p className="text-lg font-mono font-black">{waitTime} Min</p>
                    </div>
                    <div className="bg-white/5 rounded-2xl p-4 border border-white/5">
                        <ShieldCheck className="text-success mx-auto mb-2" size={20} />
                        <p className="text-[10px] uppercase font-bold text-gray-500 tracking-widest mb-1">Instance</p>
                        <p className="text-lg font-mono font-black uppercase">Reserved</p>
                    </div>
                </div>

                <div className="space-y-4">
                    <div className="flex items-start gap-4 p-4 rounded-xl bg-primary/5 border border-primary/10 text-left">
                        <AlertCircle className="text-primary shrink-0" size={20} />
                        <div className="text-xs font-medium text-gray-300 leading-relaxed">
                            <strong>Pro Tip:</strong> Sessions are limited to 2 hours of continuous play.
                            Ensure your controller is connected and recognized before the stream starts.
                        </div>
                    </div>

                    <button
                        onClick={onCancel}
                        className="w-full py-4 text-sm font-bold text-gray-500 hover:text-danger transition-colors"
                    >
                        CANCEL ALLOCATION
                    </button>
                </div>
            </div>
        </div>
    );
};

export default QueueManager;
