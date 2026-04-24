import { NextRequest, NextResponse } from "next/server";

export async function POST(req: NextRequest) {
  const form = await req.json();

  const prompt = `אתה עוזר מתנות. המשתמש מחפש מתנה עבור:
שם: ${form.name}
קשר: ${form.relation}
גיל: ${form.age}
מגדר: ${form.gender}
תחביבים: ${form.interests.join(", ")}
תקציב: ${form.budget} ש"ח
אירוע: ${form.occasion}

תן בדיוק 5 רעיונות מתנה מותאמים אישית בעברית.
החזר JSON בלבד, ללא טקסט נוסף, בפורמט:
{"gifts": [{"name": "שם המתנה", "description": "תיאור קצר", "price": "טווח מחיר בש\\"ח", "emoji": "אמוג'י"}]}`;

  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-api-key": process.env.ANTHROPIC_API_KEY!,
      "anthropic-version": "2023-06-01"
    },
    body: JSON.stringify({
      model: "claude-haiku-4-5-20251001",
      max_tokens: 1000,
      messages: [{ role: "user", content: prompt }]
    })
  });

  const data = await res.json();
  console.log("API Response:", JSON.stringify(data));

  if (!data.content) {
    return NextResponse.json({ error: data }, { status: 500 });
  }

  const text = data.content.map((b: any) => b.text || "").join("");
  const clean = text.replace(/```json|```/g, "").trim();
  const parsed = JSON.parse(clean);

  return NextResponse.json(parsed);
}