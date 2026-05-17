const eventsEl = document.querySelector("#events");
const bookingsEl = document.querySelector("#bookings");
const statusEl = document.querySelector("#status");
const bookingResult = document.querySelector("#booking-result");

function pretty(data) {
  return JSON.stringify(data, null, 2);
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || response.statusText);
  }
  return data;
}

async function loadEvents() {
  const events = await request("/api/events");
  eventsEl.innerHTML = events
    .map(
      (event) => `
        <article class="item">
          <strong>${event.title}</strong>
          <span>${event.event_id} · ${event.venue} · $${event.price} · ${event.available} tickets</span>
        </article>
      `
    )
    .join("");
}

async function loadBookings() {
  try {
    const bookings = await request("/api/bookings");
    bookingsEl.innerHTML = bookings.length
      ? bookings
          .map(
            (booking) => `
              <article class="item">
                <strong>${booking.booking_id}</strong>
                <span>${booking.event_id} · ${booking.quantity} ticket(s) · $${booking.amount} · ${booking.status}</span>
              </article>
            `
          )
          .join("")
      : "<p>No bookings yet.</p>";
  } catch (error) {
    bookingsEl.innerHTML = `<p>${error.message}</p>`;
  }
}

async function loadStatus() {
  const status = await request("/api/status");
  statusEl.innerHTML = Object.entries(status)
    .map(
      ([name, value]) => `
        <div class="status">
          <strong>${name}</strong>
          <div class="${value}">${value}</div>
        </div>
      `
    )
    .join("");
}

document.querySelector("#load-events").addEventListener("click", loadEvents);
document.querySelector("#load-bookings").addEventListener("click", loadBookings);
document.querySelector("#refresh-status").addEventListener("click", loadStatus);

document.querySelector("#booking-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    user_id: "u-1001",
    event_id: document.querySelector("#event-id").value,
    quantity: Number(document.querySelector("#quantity").value),
  };
  try {
    const result = await request("/api/bookings", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    bookingResult.textContent = pretty(result);
    await Promise.all([loadEvents(), loadBookings(), loadStatus()]);
  } catch (error) {
    bookingResult.textContent = error.message;
  }
});

Promise.all([loadEvents(), loadBookings(), loadStatus()]).catch((error) => {
  bookingResult.textContent = error.message;
});

