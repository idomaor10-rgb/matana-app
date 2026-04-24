"use client";
import { useState } from "react";

const INTERESTS = ["ספורט", "מוזיקה", "בישול", "טכנולוגיה", "אמנות", "טיולים", "קריאה", "גיימינג", "אופנה", "טבע"];
const RELATIONS = ["בן/בת זוג", "חבר/ה קרוב/ה", "הורה", "אח/אחות", "חבר לעבודה", "מורה/מנטור", "ילד/ה", "סבא/סבתא", "אחר"];

export default function Home() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ name: "", relation: "", age: "", gender: "", interests: [] as string[], budget: "", occasion: "" });
  const [loading, setLoading] = useState(false);
  const [gifts, setGifts] = useState<{name:string,description:string,price:string,emoji:string}[]>([]);
  const [error, setError] = useState("");

  const toggleInterest = (i: string) => {
    setForm(f => ({
      ...f,
      interests: f.interests.includes(i) ? f.interests.filter(x => x !== i) : [...f.interests, i]
    }));
  };

  const getGifts = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/gifts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form)
      });
      const data = await res.json();
      if (data.gifts && Array.isArray(data.gifts)) {
        setGifts(data.gifts);
        setStep(6);
      } else {
        setError("משהו השתבש, נסה שוב");
      }
    } catch (e) {
      setError("משהו השתבש, נסה שוב");
    }
    setLoading(false);
  };

  const reset = () => {
    setStep(0);
    setForm({ name: "", relation: "", age: "", gender: "", interests: [], budget: "", occasion: "" });
    setGifts([]);
  };

  const canNext = [
    form.name.trim(),
    form.relation,
    form.age,
    form.gender,
    form.interests.length > 0,
    form.budget || form.occasion.trim()
  ][step];

  const chip = (label: string, active: boolean, onClick: () => void) => (
    <button key={label} onClick={onClick} style={{
      padding: "8px 16px", borderRadius: 20,
      border: `2px solid ${active ? "#764ba2" : "#e8e0f5"}`,
      background: active ? "#764ba2" : "white",
      color: active ? "white" : "#555",
      cursor: "pointer", fontWeight: 600, fontSize: 14
    }}>{label}</button>
  );

  return (
    <div dir="rtl" style={{ minHeight: "100vh", background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", display: "flex", alignItems: "center", justifyContent: "center", padding: 20, fontFamily: "sans-serif" }}>
      <div style={{ background: "white", borderRadius: 24, padding: "32px 28px", width: "100%", maxWidth: 420, boxShadow: "0 20px 60px rgba(0,0,0,0.2)" }}>
        
        <div style={{ textAlign: "center", marginBottom: 24 }}>
          <h1 style={{ margin: 0, fontSize: 28, fontWeight: 800, color: "#2d1b69" }}>🎁 מתנה מושלמת</h1>
          <p style={{ margin: "4px 0 0", color: "#888", fontSize: 14 }}>מצא את המתנה שתשאיר חיוך</p>
        </div>

        {step === 6 && gifts && gifts.length > 0 ? (
          <div>
            <h2 style={{ textAlign: "center", fontSize: 18, fontWeight: 700, color: "#2d1b69" }}>5 רעיונות עבור {form.name} 🎉</h2>
            {gifts.map((g, i) => (
              <div key={i} style={{ display: "flex", gap: 14, padding: "14px 16px", borderRadius: 16, marginBottom: 12, background: "#f8f5ff", border: "2px solid #ede8fb" }}>
                <div style={{ fontSize: 32 }}>{g.emoji}</div>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 16, color: "#2d1b69" }}>{g.name}</div>
                  <div style={{ fontSize: 13, color: "#666" }}>{g.description}</div>
                  <div style={{ fontSize: 13, color: "#764ba2", fontWeight: 600, marginTop: 6 }}>💸 {g.price}</div>
                </div>
              </div>
            ))}
            <button onClick={reset} style={{ width: "100%", padding: 14, borderRadius: 14, border: "none", background: "linear-gradient(135deg, #667eea, #764ba2)", color: "white", fontSize: 16, fontWeight: 700, cursor: "pointer" }}>חפש מתנה נוספת 🔄</button>
          </div>

        ) : loading ? (
          <div style={{ textAlign: "center", padding: "40px 0" }}>
            <p style={{ color: "#888", fontSize: 16 }}>מחפש מתנות מושלמות... ✨</p>
          </div>

        ) : (
          <>
            <div style={{ display: "flex", justifyContent: "center", gap: 8, marginBottom: 24 }}>
              {[0,1,2,3,4,5].map(i => (
                <div key={i} style={{ width: 10, height: 10, borderRadius: "50%", background: i <= step ? "#764ba2" : "#e0e0e0" }} />
              ))}
            </div>

            {step === 0 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>🎁</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>עבור מי המתנה?</h2>
              <input style={{ width: "100%", padding: "12px 16px", borderRadius: 12, border: "2px solid #e8e0f5", fontSize: 16, boxSizing: "border-box", direction: "rtl" }}
                placeholder="שם האדם..." value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
            </div>}

            {step === 1 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>🤝</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>מה הקשר שלך ל{form.name}?</h2>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {RELATIONS.map(r => chip(r, form.relation === r, () => setForm(f => ({ ...f, relation: r }))))}
              </div>
            </div>}

            {step === 2 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>🎂</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>כמה שנים יש ל{form.name}?</h2>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {["עד 12", "13–17", "18–25", "26–35", "36–50", "50+"].map(a => chip(a, form.age === a, () => setForm(f => ({ ...f, age: a }))))}
              </div>
            </div>}

            {step === 3 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>✨</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>מה המגדר?</h2>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {["בן", "בת", "לא רלוונטי"].map(g => chip(g, form.gender === g, () => setForm(f => ({ ...f, gender: g }))))}
              </div>
            </div>}

            {step === 4 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>💡</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>מה {form.name} אוהב/ת?</h2>
              <p style={{ textAlign: "center", color: "#999", fontSize: 13 }}>בחר עד 3 תחביבים</p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {INTERESTS.map(i => (
                  <button key={i} onClick={() => (form.interests.length < 3 || form.interests.includes(i)) && toggleInterest(i)}
                    style={{ padding: "8px 16px", borderRadius: 20, border: `2px solid ${form.interests.includes(i) ? "#764ba2" : "#e8e0f5"}`, background: form.interests.includes(i) ? "#764ba2" : "white", color: form.interests.includes(i) ? "white" : "#555", cursor: "pointer", fontWeight: 600, opacity: form.interests.length >= 3 && !form.interests.includes(i) ? 0.4 : 1 }}>{i}</button>
                ))}
              </div>
            </div>}

            {step === 5 && <div>
              <div style={{ fontSize: 40, textAlign: "center" }}>💰</div>
              <h2 style={{ textAlign: "center", fontSize: 20, fontWeight: 700, color: "#2d1b69" }}>תקציב ואירוע</h2>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center", marginBottom: 16 }}>
                {["עד 50", "50–150", "150–300", "300–500", "500+"].map(b => chip(`${b} ₪`, form.budget === b, () => setForm(f => ({ ...f, budget: b }))))}
              </div>
              <input style={{ width: "100%", padding: "12px 16px", borderRadius: 12, border: "2px solid #e8e0f5", fontSize: 16, boxSizing: "border-box", direction: "rtl" }}
                placeholder="אירוע (יום הולדת, חנוכת בית...)" value={form.occasion} onChange={e => setForm(f => ({ ...f, occasion: e.target.value }))} />
            </div>}

            {error && <p style={{ color: "#e53e3e", textAlign: "center" }}>{error}</p>}

            <div style={{ display: "flex", gap: 12, marginTop: 28 }}>
              {step > 0 && <button onClick={() => setStep(s => s - 1)} style={{ padding: "14px 20px", borderRadius: 14, border: "2px solid #e8e0f5", background: "white", color: "#555", fontSize: 15, fontWeight: 600, cursor: "pointer" }}>← חזרה</button>}
              <button onClick={() => canNext && (step < 5 ? setStep(s => s + 1) : getGifts())}
                style={{ flex: 1, padding: 14, borderRadius: 14, border: "none", background: "linear-gradient(135deg, #667eea, #764ba2)", color: "white", fontSize: 16, fontWeight: 700, cursor: "pointer", opacity: canNext ? 1 : 0.4 }}>
                {step < 5 ? "הבא ←" : "מצא מתנות 🎁"}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}