import { useEffect, useState } from "react";
import { Bell, Check, X, History, User as UserIcon, HeartHandshake } from "lucide-react";
import {
  decideClaim,
  fetchHistory,
  fetchIncomingClaims,
  fetchMe,
  fetchMyObjects,
  fetchNotifications,
  getToken,
  login,
  markNotificationRead,
  register,
  setToken,
} from "../api/client";

export default function DashboardPage({ onOpenObject }) {
  const [user, setUser] = useState(null);
  const [myObjects, setMyObjects] = useState([]);
  const [history, setHistory] = useState([]);
  const [claims, setClaims] = useState([]);
  const [notifs, setNotifs] = useState([]);
  const [thankYouVisible, setThankYouVisible] = useState(false);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [isRegister, setIsRegister] = useState(false);
  const [authMsg, setAuthMsg] = useState("");

  async function loadAll() {
    if (!getToken()) return;
    try {
      const me = await fetchMe();
      setUser(me);
      const [mine, hist, inc, nf] = await Promise.all([
        fetchMyObjects(),
        fetchHistory(),
        fetchIncomingClaims(),
        fetchNotifications(),
      ]);
      setMyObjects(mine);
      setHistory(hist);
      setClaims(inc);
      setNotifs(nf);
    } catch {
      setToken(null);
      setUser(null);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleAuth(e) {
    e.preventDefault();
    setAuthMsg("");
    try {
      const data = isRegister ? await register(email, fullName, password) : await login(email, password);
      setToken(data.access_token);
      setUser(data.user);
      loadAll();
    } catch (err) {
      setAuthMsg(err.message);
    }
  }

  if (!user) {
    return (
      <div className="max-w-md mx-auto ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 space-y-4">
        <h2 className="font-display text-lg font-bold flex items-center gap-2 text-ink dark:text-ink-dark">
          <UserIcon className="w-5 h-5 text-terracotta" />
          {isRegister ? "Create your account" : "Sign in"}
        </h2>
        <form onSubmit={handleAuth} className="space-y-3">
          {isRegister && (
            <input
              type="text"
              placeholder="First name (shown to finders)"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark"
            />
          )}
          <input
            type="email"
            placeholder="Email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark"
          />
          <input
            type="password"
            placeholder="Password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark"
          />
          <button className="w-full bg-terracotta hover:bg-terracotta-hover text-white py-2 ui-ctrl text-sm font-semibold">
            {isRegister ? "Sign up" : "Sign in"}
          </button>
        </form>
        {authMsg && <div className="text-xs text-mustard">{authMsg}</div>}
        <button
          type="button"
          onClick={() => setIsRegister((v) => !v)}
          className="text-xs text-ink/65 dark:text-ink-dark/65 hover:underline"
        >
          {isRegister ? "I already have an account" : "Create a new account"}
        </button>
      </div>
    );
  }

  const firstName = (user.full_name || "").split(" ")[0] || user.full_name;

  return (
    <div className="space-y-6">
      <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-hand text-xl text-terracotta leading-none">Hi {firstName}</p>
          <h2 className="font-display text-lg font-bold text-ink dark:text-ink-dark mt-0.5">{user.full_name}</h2>
          <p className="text-xs text-ink/60 dark:text-ink-dark/60">{user.email}</p>
        </div>
        <button
          type="button"
          onClick={() => {
            setToken(null);
            setUser(null);
          }}
          className="text-xs px-3 py-1.5 ui-ctrl border border-kraft-line dark:border-[#443b31] text-ink/80 dark:text-ink-dark/80 hover:bg-kraft/30"
        >
          Sign out
        </button>
      </div>

      {thankYouVisible && (
        <div className="ui-card bg-forest-soft dark:bg-forest/20 border border-forest/30 p-4 flex items-start gap-3 text-sm text-forest">
          <HeartHandshake className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <strong>Thank you for returning that item!</strong>{" "}
            <span className="font-hand text-lg ml-1">We marked it as RETURNED on the board.</span>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-3">
          <h3 className="font-display text-sm font-bold text-ink dark:text-ink-dark">My pinned items ({myObjects.length})</h3>
          {myObjects.length === 0 ? (
            <p className="text-xs text-ink/60 dark:text-ink-dark/60">You haven&apos;t pinned anything yet.</p>
          ) : (
            <div className="space-y-2">
              {myObjects.map((o) => (
                <button
                  key={o.id}
                  type="button"
                  onClick={() => onOpenObject && onOpenObject(o.id)}
                  className="w-full text-left bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] hover:border-terracotta ui-ctrl p-3 flex items-center justify-between"
                >
                  <div>
                    <div className="text-sm font-medium text-ink dark:text-ink-dark">{o.title}</div>
                    <div className="text-[11px] text-ink/60 dark:text-ink-dark/60">
                      {o.type === "lost" ? "Lost" : "Found"} · {o.status === "resolved" ? "RETURNED" : o.status} · {o.event_date}
                    </div>
                  </div>
                  <span className="text-xs font-semibold text-terracotta">Open →</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-3">
          <h3 className="font-display text-sm font-bold text-ink dark:text-ink-dark">Notes from owners ({claims.length})</h3>
          {claims.length === 0 ? (
            <p className="text-xs text-ink/60 dark:text-ink-dark/60">No notes waiting for your reply.</p>
          ) : (
            <div className="space-y-2">
              {claims.map((c) => (
                <div key={c.id} className="bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl p-3 space-y-2">
                  <div className="text-xs text-ink/85 dark:text-ink-dark/85">{c.answer_text || "(no note written)"}</div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] uppercase font-semibold text-mustard">{c.status}</span>
                    {c.status === "pending" && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={async () => {
                            await decideClaim(c.id, "accepted");
                            setThankYouVisible(true);
                            loadAll();
                          }}
                          className="inline-flex items-center gap-1 bg-forest text-white text-xs px-2.5 py-1 ui-ctrl"
                        >
                          <Check className="w-3 h-3" /> Accept &amp; return
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            await decideClaim(c.id, "rejected");
                            loadAll();
                          }}
                          className="inline-flex items-center gap-1 bg-terracotta text-white text-xs px-2.5 py-1 ui-ctrl"
                        >
                          <X className="w-3 h-3" /> Not a match
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-3">
          <h3 className="font-display text-sm font-bold flex items-center gap-2 text-ink dark:text-ink-dark">
            <Bell className="w-4 h-4 text-mustard" /> Updates ({notifs.length})
          </h3>
          {notifs.length === 0 ? (
            <p className="text-xs text-ink/60 dark:text-ink-dark/60">No updates yet.</p>
          ) : (
            <div className="space-y-2">
              {notifs.map((n) => (
                <div
                  key={n.id}
                  className={`ui-ctrl p-3 border text-xs ${
                    n.is_read
                      ? "bg-paper/60 dark:bg-paper-dark/40 border-kraft-line dark:border-[#443b31] text-ink/55 dark:text-ink-dark/55"
                      : "bg-mustard-soft dark:bg-mustard/15 border-mustard/40 text-ink dark:text-ink-dark"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <strong>{n.title}</strong>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={async () => {
                          await markNotificationRead(n.id);
                          loadAll();
                        }}
                        className="text-[10px] font-semibold text-terracotta hover:underline"
                      >
                        Mark read
                      </button>
                    )}
                  </div>
                  <p className="mt-1">{n.body}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-3">
          <h3 className="font-display text-sm font-bold flex items-center gap-2 text-ink dark:text-ink-dark">
            <History className="w-4 h-4 text-forest" /> Returned items ({history.length})
          </h3>
          {history.length === 0 ? (
            <p className="text-xs text-ink/60 dark:text-ink-dark/60">No returned items yet.</p>
          ) : (
            <div className="space-y-2">
              {history.map((h) => (
                <div key={h.id} className="bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl p-3 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-medium text-ink dark:text-ink-dark">{h.title}</div>
                    <div className="text-ink/60 dark:text-ink-dark/60">{h.category_name} · {h.event_date}</div>
                  </div>
                  <span className="rubber-stamp text-forest border-forest">RETURNED</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
