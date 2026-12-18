import { useEffect, useState } from 'react';

const givenNames = ['Joshua', 'Grace', 'Brian', 'Faith', 'David', 'Mary', 'Kevin', 'Amina', 'Daniel', 'Ruth', 'Peter', 'Esther', 'Samuel', 'Joy', 'John', 'Mercy', 'James', 'Sarah', 'Joseph', 'Njeri', 'Michael', 'Wanjiku', 'Ali', 'Halima', 'Dennis', 'Naomi', 'Eric', 'Rebecca', 'Emmanuel', 'Patience', 'Victor', 'Zawadi'];
const familyNames = ['Kamau', 'Otieno', 'Wanjala', 'Kiptoo', 'Mwangi', 'Achieng', 'Mutua', 'Chebet', 'Njoroge', 'Omondi', 'Wekesa', 'Kariuki', 'Abdi', 'Kilonzo', 'Kipkorir', 'Muthoni', 'Odhiambo', 'Barasa', 'Kibet', 'Mumo', 'Nyambura', 'Owino', 'Wambua', 'Korir', 'Maina', 'Naliaka', 'Rono', 'Wairimu', 'Ouma', 'Gitau', 'Cheruiyot', 'Muriithi'];
const amounts = [1000, 3000, 5000, 10000, 20000, 30000, 50000, 100000];
const storageKey = 'hustler-demo-activity-day';
let fallbackDay = '';
let fallbackCount = 0;

function currentDay() {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Africa/Nairobi', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
}

function daySeed(day) {
  return [...day].reduce((hash, character) => (Math.imul(hash, 31) + character.charCodeAt(0)) >>> 0, 17);
}

function makeActivity(day, index) {
  const seed = daySeed(day);
  // An odd multiplier visits every pair exactly once before adding a middle name.
  const pair = ((index % 1024) * ((seed | 1) % 1024) + (seed >>> 10) % 1024) % 1024;
  const first = givenNames[pair % 32];
  const last = familyNames[Math.floor(pair / 32)];
  const middle = [];
  let extra = Math.floor(index / 1024);
  while (extra > 0) {
    extra -= 1;
    middle.unshift(familyNames[extra % 32]);
    extra = Math.floor(extra / 32);
  }
  const variation = (Math.imul(index + 1, 2654435761) ^ seed) >>> 0;
  return {
    id: `${day}-${index}`,
    name: [first, ...middle, last].join(' '),
    phone: `07••••••${String(variation % 100).padStart(2, '0')}`,
    amount: amounts[variation % amounts.length],
    status: ['Loan approved', 'Loan received', 'Loan approved'][variation % 3],
  };
}

async function allocateActivity(quantity) {
  const allocate = () => {
    const day = currentDay();
    let count;
    try {
      const saved = JSON.parse(window.localStorage.getItem(storageKey) || 'null');
      count = saved?.day === day && Number.isSafeInteger(saved.count) && saved.count >= 0 ? saved.count : 0;
      window.localStorage.setItem(storageKey, JSON.stringify({ day, count: count + quantity }));
    } catch {
      if (fallbackDay !== day) { fallbackDay = day; fallbackCount = 0; }
      count = fallbackCount;
      fallbackCount += quantity;
    }
    return Array.from({ length: quantity }, (_, offset) => makeActivity(day, count + offset));
  };
  // Coordinate tabs where the browser supports Web Locks.
  if (!navigator.locks?.request) return allocate();
  return navigator.locks.request(storageKey, allocate).catch(() => allocate());
}

export default function DemoActivityFeed() {
  const [items, setItems] = useState([]);
  const [paused, setPaused] = useState(() => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false);

  useEffect(() => {
    let active = true;
    allocateActivity(5).then((initial) => { if (active) setItems(initial); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (paused) return undefined;
    let active = true;
    const timer = window.setInterval(() => {
      allocateActivity(1).then(([item]) => {
        if (active) setItems((previous) => [item, ...previous].slice(0, 5));
      });
    }, 4500);
    return () => { active = false; window.clearInterval(timer); };
  }, [paused]);

  return (
    <>
      <div className="demo-activity-heading">
        <div>
          <div className="dash-fx-title">Recent Activity</div>
          <span className="demo-activity-label">Illustrative entries</span>
        </div>
        <button type="button" className="demo-activity-toggle" onClick={() => setPaused(!paused)} aria-pressed={paused}>
          {paused ? 'Resume' : 'Pause'}
        </button>
      </div>
      <div className="demo-activity-list" aria-live="off">
        {items.map((item) => (
          <div className="demo-activity-row" key={item.id}>
            <div className="demo-activity-person">
              <strong>{item.name}</strong>
              <span>{item.phone}</span>
            </div>
            <div className="demo-activity-event">
              <span>{item.status}</span>
              <strong>KSh {item.amount.toLocaleString('en-KE')}</strong>
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
