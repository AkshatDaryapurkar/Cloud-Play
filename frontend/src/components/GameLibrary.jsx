import React, { useState, useEffect } from 'react';
import { Play, Clock, Users, Search, Filter, Gamepad2, Info } from 'lucide-react';
import { api } from '../services/api';

const GameLibrary = ({ onPlay }) => {
    const [games, setGames] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState('');
    const [genre, setGenre] = useState('');
    const [genres, setGenres] = useState([]);
    const [stats, setStats] = useState({ total_vms: 0, active_sessions: 0 });

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 10000); // Periodic refresh
        return () => clearInterval(interval);
    }, [search, genre]);

    const fetchData = async () => {
        try {
            const [gamesData, genresData] = await Promise.all([
                api.games.list({ search, genre }),
                api.games.getGenres()
            ]);
            setGames(gamesData.games);
            setGenres(genresData.genres);
            setLoading(false);
        } catch (err) {
            console.error('Error fetching library data:', err);
        }
    };

    return (
        <div className="p-6 max-w-7xl mx-auto animate-fade-in">
            {/* Header & Filters */}
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6 mb-10">
                <div>
                    <h1 className="text-4xl font-extrabold tracking-tight mb-2">
                        Game <span className="text-primary italic">Library</span>
                    </h1>
                    <p className="text-gray-400">Select a title and start playing instantly on a high-end VM.</p>
                </div>

                <div className="flex w-full md:w-auto gap-3">
                    <div className="relative flex-grow md:w-64">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={18} />
                        <input
                            type="text"
                            placeholder="Search games..."
                            className="input-field w-full pl-10"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                        />
                    </div>
                    <div className="relative w-40">
                        <Filter className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={18} />
                        <select
                            className="input-field w-full pl-10 appearance-none bg-surface"
                            value={genre}
                            onChange={(e) => setGenre(e.target.value)}
                        >
                            <option value="">All Genres</option>
                            {genres.map(g => <option key={g} value={g}>{g}</option>)}
                        </select>
                    </div>
                </div>
            </div>

            {loading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                    {[...Array(8)].map((_, i) => (
                        <div key={i} className="glass-card aspect-[3/4] animate-pulse bg-white/5" />
                    ))}
                </div>
            ) : games.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                    {games.map(game => (
                        <GameCard key={game.id} game={game} onPlay={() => onPlay(game)} />
                    ))}
                </div>
            ) : (
                <div className="text-center py-20 glass-card">
                    <Gamepad2 className="mx-auto mb-4 text-gray-600" size={64} />
                    <h3 className="text-xl font-semibold">No games found</h3>
                    <p className="text-gray-400">Try adjusting your filters or search query.</p>
                </div>
            )}
        </div>
    );
};

const GameCard = ({ game, onPlay }) => {
    const isAvailable = game.available_vms > 0;
    const queueLength = game.queue_length || 0;

    return (
        <div className="glass-card group overflow-hidden hover:scale-[1.02] transition-all duration-300">
            {/* Cover Image */}
            <div className="relative aspect-[3/4] overflow-hidden">
                <img
                    src={game.cover_image || 'https://via.placeholder.com/300x400?text=No+Image'}
                    alt={game.name}
                    className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-background via-background/20 to-transparent" />

                {/* Genre Badge */}
                <div className="absolute top-3 left-3">
                    <span className="badge bg-primary/80 backdrop-blur-md shadow-lg">{game.genre}</span>
                </div>

                {/* Requirements Tip */}
                <div className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 transition-opacity">
                    <div className="p-2 glass-button rounded-full cursor-help" title={`${game.required_ram_mb}MB RAM, ${game.required_vcpus} vCPU`}>
                        <Info size={16} />
                    </div>
                </div>

                {/* Status Overlay */}
                <div className="absolute bottom-4 left-4 right-4 flex justify-between items-center z-10">
                    <div className="flex items-center gap-1.5 text-xs font-semibold backdrop-blur-md bg-black/40 px-2.5 py-1 rounded-full border border-white/5">
                        <div className={`w-2 h-2 rounded-full ${isAvailable ? "bg-success" : "bg-danger"}`} />
                        <span className="text-gray-200">
                            {isAvailable ? "Available" : "Full"}
                        </span>
                    </div>
                </div>
            </div>

            {/* Details */}
            <div className="p-5">
                <h3 className="text-xl font-bold mb-1 truncate leading-tight group-hover:text-primary transition-colors">
                    {game.name}
                </h3>
                <p className="text-gray-400 text-sm mb-5 line-clamp-2 h-10 leading-relaxed font-medium">
                    {game.description || "No description available."}
                </p>

                <button
                    onClick={onPlay}
                    className={`w-full py-3 px-4 rounded-xl flex items-center justify-center gap-2.5 font-bold transition-all ${isAvailable
                        ? 'btn-primary'
                        : 'bg-accent/10 border border-accent/20 text-accent hover:bg-accent hover:text-black shadow-lg shadow-accent/5'
                        }`}
                >
                    {isAvailable ? <Play size={20} fill="currentColor" /> : <Clock size={20} />}
                    {isAvailable ? 'PLAY INSTANT' : `JOIN QUEUE (${queueLength})`}
                </button>
            </div>
        </div>
    );
};

export default GameLibrary;
