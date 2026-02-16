import React from 'react';
import { Settings, Info, Gamepad2, Activity, Play, ShieldCheck, X } from 'lucide-react';

const VMStatus = ({ vm, onReboot, onTerminate }) => {
    if (!vm) return null;

    const getStatusColor = (state) => {
        switch (state?.toLowerCase()) {
            case 'running': return 'text-success bg-success/10 border-success/20';
            case 'creating': return 'text-primary bg-primary/10 border-primary/20 animate-pulse';
            case 'stopped': return 'text-gray-400 bg-white/5 border-white/10';
            case 'error': return 'text-danger bg-danger/10 border-danger/20';
            default: return 'text-accent bg-accent/10 border-accent/20';
        }
    };

    return (
        <div className="glass-card overflow-hidden">
            {/* Header */}
            <div className="p-6 border-b border-white/5 flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-2xl bg-white/5 flex items-center justify-center">
                        <Gamepad2 size={24} className="text-primary" />
                    </div>
                    <div>
                        <h3 className="text-xl font-bold">{vm.name || 'Game Instance'}</h3>
                        <p className="text-xs font-mono text-gray-500 uppercase tracking-widest">{vm.id || 'vm-xxxx-xxxx'}</p>
                    </div>
                </div>
                <div className={`badge px-4 py-1.5 border ${getStatusColor(vm.state)}`}>
                    {vm.state || 'Unknown'}
                </div>
            </div>

            {/* Detailed Specs */}
            <div className="p-6 grid grid-cols-2 md:grid-cols-4 gap-6 bg-white/2">
                <DetailItem icon={<Activity size={16} />} label="vCPUs" value={vm.vcpus || 2} />
                <DetailItem icon={<ShieldCheck size={16} />} label="RAM" value={`${vm.ram_mb || 2048}MB`} />
                <DetailItem icon={<Info size={16} />} label="Direct IP" value={vm.ip_address || 'Allocating...'} />
                <DetailItem icon={<Settings size={16} />} label="Region" value="US-West-2" />
            </div>

            {/* Real-time Usage Gauges */}
            <div className="p-6 space-y-6">
                <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold uppercase tracking-widest text-gray-500">
                        <span>CPU UTILIZATION</span>
                        <span className="text-gray-300">42%</span>
                    </div>
                    <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                        <div className="h-full bg-primary" style={{ width: '42%' }} />
                    </div>
                </div>

                <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold uppercase tracking-widest text-gray-500">
                        <span>MEMORY PRESSURE</span>
                        <span className="text-gray-300">1.2 GB / 2.0 GB</span>
                    </div>
                    <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                        <div className="h-full bg-success" style={{ width: '60%' }} />
                    </div>
                </div>
            </div>

            {/* Footer Actions */}
            <div className="p-6 bg-white/5 border-t border-white/5 flex justify-between gap-4">
                <div className="flex gap-2">
                    <button onClick={onReboot} className="glass-button p-3 rounded-xl flex items-center gap-2 text-sm font-bold">
                        <Activity size={16} /> Reboot
                    </button>
                    <button className="glass-button p-3 rounded-xl flex items-center gap-2 text-sm font-bold">
                        <Settings size={16} /> Config
                    </button>
                </div>
                <button
                    onClick={onTerminate}
                    className="px-6 py-3 bg-danger/10 border border-danger/20 text-danger hover:bg-danger hover:text-white rounded-xl text-sm font-bold transition-all"
                >
                    Terminate Instance
                </button>
            </div>
        </div>
    );
};

const DetailItem = ({ icon, label, value }) => (
    <div className="flex items-start gap-3">
        <div className="p-2 rounded-lg bg-white/5 text-gray-400">
            {icon}
        </div>
        <div>
            <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest leading-none mb-1">{label}</p>
            <p className="text-sm font-bold text-gray-200">{value}</p>
        </div>
    </div>
);

export default VMStatus;
