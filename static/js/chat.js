document.addEventListener("DOMContentLoaded", () => {
  if (window.firstQuestion) {
    const aiStart = document.createElement("div");
    aiStart.className = "flex items-end gap-3 p-4";
    aiStart.innerHTML = `
      <div class="flex flex-1 flex-col gap-1 items-start">
        <p class="text-[#6e7377] text-[13px] font-normal leading-normal max-w-[360px]">AI Interviewer</p>
        <p class="text-base font-normal leading-normal flex max-w-[360px] rounded-xl px-4 py-3 bg-[#ecedee] text-[#141415]">
          ${window.firstQuestion}
        </p>
      </div>
    `;
    document.querySelector(".layout-content-container").appendChild(aiStart);
  }

  const input = document.querySelector("input[placeholder='Type your answer here...']");
  const form = document.getElementById("answer-form");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const answer = input.value.trim();
    if (!answer) return;

    // Clear input
    input.value = "";

    // Add user bubble
    const userMessage = document.createElement("div");
    userMessage.className = "flex items-end gap-3 p-4 justify-end";
    userMessage.innerHTML = `
      <div class="flex flex-1 flex-col gap-1 items-end">
        <p class="text-[#6e7377] text-[13px] font-normal leading-normal max-w-[360px] text-right">Candidate</p>
        <p class="text-base font-normal leading-normal flex max-w-[360px] rounded-xl px-4 py-3 bg-[#5b6570] text-neutral-50">
          ${answer}
        </p>
      </div>
    `;
    document.querySelector(".layout-content-container").appendChild(userMessage);

    // Send to backend
    const res = await fetch("/send_response", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: `answer=${encodeURIComponent(answer)}`
    });

    const data = await res.json();

    // Add feedback bubble
    const aiMessage = document.createElement("div");
    aiMessage.className = "flex items-end gap-3 p-4";
    aiMessage.innerHTML = `
      <div class="flex flex-1 flex-col gap-1 items-start">
        <p class="text-[#6e7377] text-[13px] font-normal leading-normal max-w-[360px]">AI Interviewer</p>
        <p class="text-base font-normal leading-normal flex max-w-[360px] rounded-xl px-4 py-3 bg-[#ecedee] text-[#141415]">
          ${data.feedback}
        </p>
      </div>
    `;
    document.querySelector(".layout-content-container").appendChild(aiMessage);

    // Add next question bubble
    const nextQuestion = document.createElement("div");
    nextQuestion.className = "flex items-end gap-3 p-4";
    nextQuestion.innerHTML = `
      <div class="flex flex-1 flex-col gap-1 items-start">
        <p class="text-[#6e7377] text-[13px] font-normal leading-normal max-w-[360px]">AI Interviewer</p>
        <p class="text-base font-normal leading-normal flex max-w-[360px] rounded-xl px-4 py-3 bg-[#ecedee] text-[#141415]">
          ${data.next_question}
        </p>
      </div>
    `;
    document.querySelector(".layout-content-container").appendChild(nextQuestion);
  });
});