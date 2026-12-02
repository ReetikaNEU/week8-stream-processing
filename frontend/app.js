"use strict";

// Local preview only. Real AWS integration comes next.
const demoEmails = [
  {
    message_id: "demo-001",
    folder: "INBOX",
    category: "INVOICE",
    sender: "billing@example.test",
    subject: "November Invoice",
    body: "Your November invoice is ready for payment."
  },
  {
    message_id: "demo-002",
    folder: "INBOX",
    category: "MEETING",
    sender: "team@example.test",
    subject: "Project Meeting",
    body: "Our system design meeting is scheduled for Friday."
  },
  {
    message_id: "demo-003",
    folder: "INBOX",
    category: "NEWSLETTER",
    sender: "news@example.test",
    subject: "Technology Newsletter",
    body: "Explore the latest distributed systems articles."
  },
  {
    message_id: "demo-004",
    folder: "LATE",
    category: "INVOICE",
    sender: "billing@example.test",
    subject: "Delayed Invoice",
    body: "This email arrived after the event-time window closed."
  }
];

const status = document.getElementById("status");
const emailList = document.getElementById("email-list");
const viewer = document.getElementById("email-viewer");
const searchInput = document.getElementById("search-input");

let currentFolder = "INBOX";
let currentSearch = "";

function renderEmails() {
  const matching = demoEmails.filter(email => {
    const folderMatch =
      currentFolder === "INBOX"
        ? email.folder === "INBOX"
        : currentFolder === "LATE"
          ? email.folder === "LATE"
          : email.category === currentFolder && email.folder !== "LATE";

    const searchMatch = (
      email.subject + " " + email.body
    ).toLowerCase().includes(currentSearch);

    return folderMatch && searchMatch;
  });

  emailList.replaceChildren();

  if (!matching.length) {
    const empty = document.createElement("p");
    empty.textContent = "No matching sample emails.";
    emailList.append(empty);
  }

  for (const email of matching) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "email-item";
    button.textContent = `${email.subject} — ${email.sender}`;
    button.addEventListener("click", () => showEmail(email));
    emailList.append(button);
  }

  status.textContent =
    `DEMO MODE — ${matching.length} sample message(s). ` +
    "Not connected to AWS.";
}

function showEmail(email) {
  viewer.replaceChildren();

  const heading = document.createElement("h3");
  heading.textContent = email.subject;

  const sender = document.createElement("p");
  sender.textContent = `From: ${email.sender}`;

  const body = document.createElement("p");
  body.textContent = email.body;

  viewer.append(heading, sender, body);
}

document.querySelectorAll("[data-folder]").forEach(button => {
  button.addEventListener("click", () => {
    currentFolder = button.dataset.folder;

    document.querySelectorAll("[data-folder]").forEach(item => {
      item.classList.toggle("active", item === button);
    });

    renderEmails();
  });
});

document.getElementById("search-form").addEventListener(
  "submit",
  event => {
    event.preventDefault();
    currentSearch = searchInput.value.trim().toLowerCase();
    renderEmails();
  }
);

document.getElementById("login-btn").addEventListener(
  "click",
  () => {
    status.textContent =
      "Cognito sign-in is not connected yet. This is a local preview.";
  }
);

document.getElementById("account-email").textContent =
  "Local demo — not signed in";

document.querySelector('[data-folder="INBOX"]').classList.add("active");

renderEmails();

// Demo recommendations. Real OpenSearch results come later.
const demoRecommendations = [
  {
    title: "Distributed Systems Weekly",
    topic: "Technology",
    body: "Explore cloud architecture, system design, and distributed systems."
  },
  {
    title: "Finance Digest",
    topic: "Finance",
    body: "Read about financial markets, budgets, and industry trends."
  },
  {
    title: "Tech Careers",
    topic: "Technology",
    body: "Discover engineering careers, interviews, and technical skills."
  }
];

function renderRecommendations() {
  const container = document.getElementById("recommendation-list");
  container.replaceChildren();

  const notice = document.createElement("p");
  notice.textContent = "DEMO RECOMMENDATIONS — sample data";
  container.append(notice);

  for (const recommendation of demoRecommendations) {
    const card = document.createElement("div");
    card.className = "recommendation-item";

    const button = document.createElement("button");
    button.type = "button";
    button.className = "email-item";
    button.textContent = recommendation.title;

    const topic = document.createElement("p");
    topic.textContent = recommendation.topic;

    button.addEventListener("click", () => {
      showEmail({
        subject: recommendation.title,
        sender: "demo@example.test",
        body: recommendation.body
      });
    });

    card.append(button, topic);
    container.append(card);
  }
}

renderRecommendations();
