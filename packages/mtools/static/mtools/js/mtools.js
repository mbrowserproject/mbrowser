/* MTools Frontend Logic */
const mtools = {
  csrfToken: null,
  currentMonth: null,
  currentYear: null,

  init() {
    this.csrfToken = document.querySelector('meta[name="csrf-token"]').content;
    this.currentMonth = new Date().getMonth() + 1;
    this.currentYear = new Date().getFullYear();
    this.updateClock();
    setInterval(() => this.updateClock(), 1000);
    this.renderCalendar();
    this.loadWeather();
    this.loadNotes();
  },

  async updateClock() {
    try {
      const r = await fetch('/mtools/api/time');
      const d = await r.json();
      document.getElementById('clock-time').textContent = d.time || '--:--:--';
      if (d.jalali) {
        document.getElementById('jalali-date').textContent =
          `${d.jalali.year}/${d.jalali.month}/${d.jalali.day} - ${d.jalali.weekday}`;
      }
    } catch (e) { console.error('Clock error:', e); }
  },

  renderCalendar() {
    const grid = document.getElementById('calendar-grid');
    const my = document.getElementById('cal-month-year');
    my.textContent = `${this.currentMonth}/${this.currentYear}`;
    
    // Simplified calendar - in production use proper Jalali conversion
    const daysInMonth = this.getDaysInJalaliMonth(this.currentYear, this.currentMonth);
    const firstDay = this.getFirstDayOfJalaliMonth(this.currentYear, this.currentMonth);
    
    let html = '';
    // Saturday-start offset (Saturday = 0 in Islamic calendar)
    const offset = (firstDay + 1) % 7;
    for (let i = 0; i < offset; i++) html += '<div class="calendar-cell"></div>';
    for (let d = 1; d <= daysInMonth; d++) {
      const isToday = (d === new Date().getDate() && this.currentMonth === new Date().getMonth() + 1);
      html += `<div class="calendar-cell ${isToday ? 'today' : ''}">${d}</div>`;
    }
    grid.innerHTML = html;
  },

  getDaysInJalaliMonth(year, month) {
    // Simplified; proper implementation needs jalaali calendar algorithm
    if (month <= 6) return 31;
    if (month <= 11) return 30;
    // Esfand: 30 days, or 29 in leap year
    const isLeap = ((year - 1379) % 128 % 30 < 1); // simplified leap check
    return isLeap ? 29 : 30;
  },

  getFirstDayOfJalaliMonth(year, month) {
    // Simplified; would need proper algorithm for production
    return (year + month * 7) % 7;
  },

  prevMonth() {
    this.currentMonth--;
    if (this.currentMonth < 1) { this.currentMonth = 12; this.currentYear--; }
    this.renderCalendar();
  },

  nextMonth() {
    this.currentMonth++;
    if (this.currentMonth > 12) { this.currentMonth = 1; this.currentYear++; }
    this.renderCalendar();
  },

  async loadWeather() {
    const city = document.getElementById('city-selector').value;
    const box = document.getElementById('weather-display');
    box.textContent = 'Loading...';
    try {
      const r = await fetch(`/mtools/api/weather?city=${city}`);
      const d = await r.json();
      if (d.ok) {
        box.innerHTML = `<strong>${d.name}</strong><br>${d.temperature}°C (feels ${d.feels_like}°C)`;
      } else { box.textContent = d.error || 'Weather unavailable'; }
    } catch (e) { box.textContent = 'Connection error'; }
  },

  calcInput(val) {
    const inp = document.getElementById('calc-expression');
    inp.value += val;
  },

  calcClear() {
    document.getElementById('calc-expression').value = '';
    document.getElementById('calc-result').textContent = '';
  },

  async calcResult() {
    const expr = document.getElementById('calc-expression').value;
    if (!expr) return;
    try {
      const r = await fetch('/mtools/api/calculator', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expression: expr })
      });
      const d = await r.json();
      document.getElementById('calc-result').textContent = d.ok ? d.result : d.error;
    } catch (e) { document.getElementById('calc-result').textContent = 'Error'; }
  },

  async loadNotes() {
    try {
      const r = await fetch('/mtools/api/notes');
      const d = await r.json();
      this.renderNotes(d.notes || []);
    } catch (e) { console.error('Notes load error:', e); }
  },

  renderNotes(notes) {
    const list = document.getElementById('notes-list');
    list.innerHTML = notes.map(n => `
      <div class="note-item">
        <div class="note-item-title">${n.title || 'Untitled'}</div>
        <div>${n.body || ''}</div>
        <div class="note-actions">
          <button onclick="mtools.editNote('${n.id}')">Edit</button>
          <button onclick="mtools.deleteNote('${n.id}')">Delete</button>
        </div>
      </div>
    `).join('') || '<em>No notes yet</em>';
  },

  async saveNote() {
    const title = document.getElementById('note-title').value.trim();
    const body = document.getElementById('note-body').value.trim();
    if (!title && !body) return alert('Enter title or body');
    try {
      const r = await fetch('/mtools/api/notes', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': this.csrfToken },
        body: JSON.stringify({ action: 'create', title, body })
      });
      const d = await r.json();
      if (d.ok) {
        document.getElementById('note-title').value = '';
        document.getElementById('note-body').value = '';
        this.renderNotes(d.notes);
      } else alert(d.error);
    } catch (e) { alert('Save failed'); }
  },

  async deleteNote(id) {
    if (!confirm('Delete this note?')) return;
    try {
      const r = await fetch('/mtools/api/notes', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': this.csrfToken },
        body: JSON.stringify({ action: 'delete', id })
      });
      const d = await r.json();
      if (d.ok) this.renderNotes(d.notes);
    } catch (e) { alert('Delete failed'); }
  },

  editNote(id) {
    // Load note into editor (simplified)
    alert('Edit not yet implemented in this version');
  }
};

document.addEventListener('DOMContentLoaded', () => mtools.init());
