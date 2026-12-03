import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

const FALLBACK_ACCOUNTS = {
  business_user: { username: 'business_user', password: 'Password123!' },
  supply_chain_manager: { username: 'manager', password: 'Password123!' },
  domain_expert: { username: 'expert', password: 'Password123!' },
  compliance_reviewer: { username: 'compliance', password: 'Password123!' },
  admin: { username: 'admin', password: 'Password123!' },
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('sc_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      localStorage.removeItem('sc_user');
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('sc_token'));
  const [demoAccounts, setDemoAccounts] = useState([]);

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('sc_token');
    localStorage.removeItem('sc_user');
  };

  useEffect(() => {
    // Fetch pre-seeded demo accounts from backend
    fetch('/api/v1/auth/demo-accounts')
      .then(res => (res.ok ? res.json() : []))
      .then(data => {
        if (Array.isArray(data)) setDemoAccounts(data);
      })
      .catch(err => console.error("Failed to load demo accounts:", err));
  }, []);

  useEffect(() => {
    // Validate existing stored token on startup so stale tokens never crash the UI
    if (!token) return;
    fetch('/api/v1/auth/me', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => {
        if (res.status === 401 || res.status === 403) {
          logout();
          return null;
        }
        return res.ok ? res.json() : null;
      })
      .then(me => {
        if (me && me.username) {
          const normalized = {
            username: me.username,
            role: me.role,
            role_label: me.role_label,
            user_id: me.id,
            full_name: me.full_name,
          };
          setUser(normalized);
          localStorage.setItem('sc_user', JSON.stringify(normalized));
        }
      })
      .catch(() => {
        // Keep current session if backend is temporarily unreachable
      });
  }, [token]);

  const login = async (username, password) => {
    const res = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    if (!res.ok) {
      let detail = 'Authentication failed';
      try {
        const err = await res.json();
        detail = err.detail || detail;
      } catch {}
      throw new Error(detail);
    }
    const data = await res.json();
    const userObj = {
      username: data.username,
      role: data.role,
      role_label: data.role_label,
      user_id: data.user_id
    };
    setToken(data.access_token);
    setUser(userObj);
    localStorage.setItem('sc_token', data.access_token);
    localStorage.setItem('sc_user', JSON.stringify(userObj));
    return data;
  };

  const switchRole = async (roleKey) => {
    const match = demoAccounts.find(a => a.role === roleKey) || FALLBACK_ACCOUNTS[roleKey];
    if (!match) return;
    try {
      await login(match.username, match.password);
    } catch (err) {
      console.error("Failed to switch role:", err);
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, login, logout, switchRole, demoAccounts }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
