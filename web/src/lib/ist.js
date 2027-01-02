export function getIstGreeting() {
  const now = new Date();
  const istHour = Number(
    new Intl.DateTimeFormat('en-IN', {
      timeZone: 'Asia/Kolkata',
      hour: 'numeric',
      hour12: false,
    }).format(now)
  );
  const dateStr = new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    weekday: 'long',
    month: 'short',
    day: '2-digit',
    year: 'numeric',
  }).format(now);

  let greeting = 'Good night';
  if (istHour >= 5 && istHour < 12) greeting = 'Good morning';
  else if (istHour >= 12 && istHour < 17) greeting = 'Good afternoon';
  else if (istHour >= 17 && istHour < 21) greeting = 'Good evening';

  return `${greeting} · ${dateStr} IST`;
}
