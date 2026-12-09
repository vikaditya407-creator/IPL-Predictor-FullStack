import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { FiMenu, FiX, FiHome, FiTarget, FiTrendingUp, FiUsers, FiCpu } from 'react-icons/fi';

function Navbar() {
  const [isOpen, setIsOpen] = React.useState(false);
  const location = useLocation();

  const navItems = [
    { to: '/', label: 'Dashboard', icon: <FiHome className="w-4 h-4" /> },
    { to: '/match-predictor', label: 'Match Predictor', icon: <FiTarget className="w-4 h-4" /> },
    { to: '/score-simulator', label: 'Score & Chase', icon: <FiTrendingUp className="w-4 h-4" /> },
    { to: '/players', label: 'Players', icon: <FiUsers className="w-4 h-4" /> },
  ];

  return (
    <nav className="bg-slate-950/90 backdrop-blur-md border-b border-slate-800 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex items-center">
            <Link to="/" className="flex items-center space-x-2.5">
              <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-orange-500 to-amber-500 flex items-center justify-center text-slate-950 shadow-md shadow-orange-500/20">
                <FiCpu className="w-5 h-5" />
              </div>
              <div>
                <span className="text-lg font-extrabold tracking-tight text-white">IPL AI</span>
                <span className="ml-1.5 text-xs font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-orange-500/15 text-orange-400 border border-orange-500/30">
                  Analytics
                </span>
              </div>
            </Link>
          </div>

          <div className="hidden md:flex items-center space-x-1.5">
            {navItems.map((item) => {
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`px-3.5 py-2 rounded-lg text-sm font-medium flex items-center space-x-2 transition-all ${
                    active
                      ? 'bg-slate-800 text-orange-400 border border-slate-700 shadow-sm'
                      : 'text-slate-300 hover:bg-slate-900 hover:text-white border border-transparent'
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </div>

          <div className="md:hidden flex items-center">
            <button
              onClick={() => setIsOpen(!isOpen)}
              aria-label="Toggle navigation menu"
              className="inline-flex items-center justify-center p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
            >
              {isOpen ? <FiX className="h-6 w-6" /> : <FiMenu className="h-6 w-6" />}
            </button>
          </div>
        </div>
      </div>

      {isOpen && (
        <div className="md:hidden bg-slate-950 border-t border-slate-800">
          <div className="px-3 pt-2 pb-3 space-y-1">
            {navItems.map((item) => {
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  onClick={() => setIsOpen(false)}
                  className={`flex items-center space-x-2.5 px-3 py-2.5 rounded-lg text-base font-medium ${
                    active
                      ? 'bg-slate-800 text-orange-400'
                      : 'text-slate-300 hover:bg-slate-900 hover:text-white'
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </nav>
  );
}

export default Navbar;
