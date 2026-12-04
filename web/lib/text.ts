export const DISCLAIMER =
  "המידע מבוסס על מסמכים ציבוריים ואינו מהווה ייעוץ משפטי או השקעות. יש לבדוק מול המקור.";

export const SOURCE_NAME = "הרשות הממשלתית להתחדשות עירונית";

export function formatNumber(n: number): string {
  return n.toLocaleString("he-IL");
}

export function formatDate(isoDate: string): string {
  const [y, m, d] = isoDate.split("-");
  return `${d}.${m}.${y}`;
}
