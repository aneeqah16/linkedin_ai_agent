
// =====================================
// 1. API CONFIGURATION
// =====================================

const API_BASE_URL = "http://127.0.0.1:8000";


// =====================================
// 2. GET HTML ELEMENTS
// =====================================

const modeInput = document.getElementById("mode");
const topicInput = document.getElementById("topic");

const documentUpload = document.getElementById("document-upload");
const documentFile = document.getElementById("document-file");
const documentStatus = document.getElementById("document-status");
const topicLabel = document.getElementById("topic-label");

const generateBtn = document.getElementById("generate-btn");

const approveBtn = document.getElementById("approve-btn");
const reviseBtn = document.getElementById("revise-btn");
const rejectBtn = document.getElementById("reject-btn");

const feedbackInput = document.getElementById("feedback");

const postContent = document.getElementById("post-content");
const criticContent = document.getElementById("critic-content");
const researchContent = document.getElementById("research-content");

const statusMessage = document.getElementById("status-message");
const workflowStatus = document.getElementById("workflow-status");

const dashboardLink = document.getElementById("dashboard-link");
const createLink = document.getElementById("create-link");
const historyLink = document.getElementById("history-link");
const historyList = document.getElementById("history-list");


const loadingStatus = document.getElementById("loading-status");
const loadingMessage = document.getElementById("loading-message");

const linkedinStatus = document.getElementById("linkedin-status");
const linkedinConnectBtn = document.getElementById("linkedin-connect-btn");
const postCounter = document.getElementById("post-counter");
const progressSteps = document.getElementById("progress-steps");


// =====================================
// 3. STORE CURRENT WORKFLOW INFORMATION
// =====================================
let currentDocument = null;
let currentThreadId = null;


// =====================================
// 4. HELPER FUNCTIONS
// =====================================

// Enable or disable review buttons
function setReviewButtons(enabled) {
    approveBtn.disabled = !enabled;
    reviseBtn.disabled = !enabled;
    rejectBtn.disabled = !enabled;
}


// Display the generated post
function displayPost(post) {
    postContent.textContent = post || "No post was generated.";

    const length = (post || "").length;

    postCounter.textContent = post
        ? `${length.toLocaleString()} / 3,000 characters`
        : "";

    postCounter.classList.toggle("over-limit", length > 3000);
}

async function restoreWorkflow() {

    
    const savedThreadId = localStorage.getItem("currentThreadId");
    

    if (!savedThreadId) {
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/workflow/${savedThreadId}`
        );

        if (!response.ok) {
            throw new Error("Could not restore the saved workflow.");
        }

        const data = await response.json();

        currentThreadId = data.thread_id;

        displayPost(data.post);
       if (data.post) {
            const savedPosts = JSON.parse(localStorage.getItem("postHistory")) || [];

            const alreadySaved = savedPosts.some(function (item) {
                return item.post === data.post;
            });

            if (!alreadySaved) {
                savePostToHistory(
                    data.post,
                    topicInput.value || "Restored post",
                    modeInput.value || "manual",
                    data.status
                );
            }
        }
        displayCritique(data.critique);
        displayResearch(data.research_results);

        workflowStatus.textContent = data.status || "Unknown";
        updateStatus(`Restored workflow: ${data.status}`);

        setReviewButtons(data.has_pending_approval);

    } catch (error) {
        console.error("Workflow restoration failed:", error);
        updateStatus("Could not restore the previous workflow.");
    }
}


function displayResearch(results) {
    researchContent.innerHTML = "";

    if (!results || results.length === 0) {
        researchContent.textContent = "No research results available.";
        return;
    }

    results.forEach(function (item) {
        const researchItem = document.createElement("div");
        researchItem.className = "research-item";

        const isDocument = item.origin === "document";

        const badge = document.createElement("span");
        badge.className = isDocument ? "source-badge document" : "source-badge web";
        badge.textContent = isDocument ? "Your file" : "Web";

        const title = document.createElement("h3");
        title.textContent = item.title || "Untitled source";

        const content = document.createElement("p");
        content.textContent = item.content || "No summary available.";

        researchItem.appendChild(badge);
        researchItem.appendChild(title);
        researchItem.appendChild(content);

        if (item.url && (item.url.startsWith("https://") || item.url.startsWith("http://"))) {
            const link = document.createElement("a");
            link.href = item.url;
            link.textContent = "View original source";
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            researchItem.appendChild(link);
        }

        researchContent.appendChild(researchItem);
    });
}

function displayHistory() {
    const savedPosts = JSON.parse(localStorage.getItem("postHistory")) || [];

    historyList.innerHTML = "";

    if (savedPosts.length === 0) {
        historyList.textContent = "No saved posts yet.";
        return;

    }

    savedPosts.forEach(function (item) {
        const card = document.createElement("div");
        card.className = "history-card";
        card.style.cursor = "pointer";

    card.addEventListener("click", async function () {
        if (!item.thread_id) {
            displayPost(item.post);

            topicInput.value = item.topic;
            modeInput.value = item.mode;

            workflowStatus.textContent = item.status;
            updateStatus("This saved post has no workflow ID.");
            setReviewButtons(false);

            return;
        }

        try {
            updateStatus("Loading saved workflow...");

            const data = await getNormalRequest(
                `/workflow/${item.thread_id}`
            );

            currentThreadId = data.thread_id;
            localStorage.setItem("currentThreadId", currentThreadId);

            displayPost(data.post);
            displayCritique(data.critique);
            displayResearch(data.research_results);

            topicInput.value = item.topic;
            modeInput.value = item.mode;

            workflowStatus.textContent = data.status;

            setReviewButtons(data.has_pending_approval);

            updateStatus("Saved workflow loaded successfully.");

        } catch (error) {
            updateStatus("Could not load the saved workflow.");
            console.error(error);
        }
    });

        const title = document.createElement("h3");
        title.textContent = item.topic;

        const date = document.createElement("p");
        date.textContent = new Date(item.timestamp).toLocaleString();

        const status = document.createElement("p");
        status.textContent = "Status: " + item.status;

        const post = document.createElement("p");
        post.textContent = item.post;

        card.appendChild(title);
        card.appendChild(date);
        card.appendChild(status);
        card.appendChild(post);

        historyList.appendChild(card);
    });
}
function showLoading(message) {
    resetProgress();
    loadingStatus.style.display = "block";
    loadingMessage.textContent = message;
    generateBtn.disabled = true;
}
const PROGRESS_STEPS = [
    ["research_node", "Research"],
    ["analysis_node", "Analysis"],
    ["planner_node", "Plan"],
    ["writer_node", "Write"],
    ["verification", "Verify claims"],
    ["critic_node", "Critique"],
    ["approval_node", "Your review"]
];

function resetProgress() {
    progressSteps.innerHTML = "";

    PROGRESS_STEPS.forEach(function ([node, label]) {
        const item = document.createElement("li");
        item.dataset.node = node;
        item.textContent = label;
        progressSteps.appendChild(item);
    });
}

// A node update means that node has finished, so the next step is now active
function markProgress(node) {
    const items = Array.from(progressSteps.children);
    const index = items.findIndex(function (item) {
        return item.dataset.node === node;
    });

    if (index === -1) {
        return;
    }

    items.forEach(function (item, position) {
        if (position <= index) {
            item.className = "done";
        } else if (position === index + 1) {
            item.className = "active";
        } else {
            item.className = "";
        }
    });
}
function hideLoading() {
    loadingStatus.style.display = "none";
    generateBtn.disabled = false;
}

function savePostToHistory(post, topic, mode, status) {
    if (!post || post.trim() === "") {
        return;
    }

    const savedPosts = JSON.parse(localStorage.getItem("postHistory")) || [];

    const entry = {
        topic: topic,
        mode: mode,
        post: post,
        status: status,
        thread_id: currentThreadId,
        timestamp: new Date().toISOString()
};

    savedPosts.unshift(entry);

    localStorage.setItem("postHistory", JSON.stringify(savedPosts));

    displayHistory();
}


// Display critic feedback and scores
function appendCritiqueList(parent, heading, items) {
    if (!items || items.length === 0) {
        return;
    }

    const title = document.createElement("h4");
    title.textContent = heading;

    const list = document.createElement("ul");

    items.forEach(function (text) {
        const item = document.createElement("li");
        item.textContent = text;
        list.appendChild(item);
    });

    parent.appendChild(title);
    parent.appendChild(list);
}


// Display critic feedback and scores
function displayCritique(critique) {

    criticContent.innerHTML = "";

    if (!critique) {
        criticContent.textContent = "No critic feedback available.";
        return;
    }

    const approved = critique.decision === "approved";

    const decision = document.createElement("span");
    decision.className = approved
        ? "decision-badge approved"
        : "decision-badge needs-revision";
    decision.textContent = approved
        ? "Critic: approved"
        : "Critic: needs revision";
    criticContent.appendChild(decision);

    const scores = [
        ["Overall", critique.overall_score],
        ["Relevance", critique.relevance_score],
        ["Insight", critique.insight_score],
        ["Structure", critique.structure_score],
        ["Audience fit", critique.audience_fit_score]
    ];

    const scoreGrid = document.createElement("div");
    scoreGrid.className = "score-grid";

    scores.forEach(function ([label, value]) {
        if (value === undefined || value === null) {
            return;
        }

        const row = document.createElement("div");
        row.className = "score-row";

        const name = document.createElement("span");
        name.textContent = label;

        const track = document.createElement("div");
        track.className = "score-track";

        const fill = document.createElement("div");
        fill.className = "score-fill";
        fill.style.width = `${Math.max(0, Math.min(10, value)) * 10}%`;
        track.appendChild(fill);

        const number = document.createElement("span");
        number.textContent = `${value}/10`;

        row.appendChild(name);
        row.appendChild(track);
        row.appendChild(number);
        scoreGrid.appendChild(row);
    });

    criticContent.appendChild(scoreGrid);

    appendCritiqueList(criticContent, "Weaknesses", critique.weaknesses);
    appendCritiqueList(criticContent, "Strengths", critique.strengths);
    appendCritiqueList(
        criticContent,
        "Improvement suggestions",
        critique.improvement_suggestions
    );

    const details = [
        ["Factual accuracy", critique.factual_accuracy],
        ["Relevance", critique.relevance],
        ["Hook quality", critique.hook_quality],
        ["Readability", critique.readability],
        ["Authenticity", critique.authenticity]
    ].filter(function ([label, value]) {
        return value;
    });

    if (details.length > 0) {
        const wrapper = document.createElement("details");

        const summary = document.createElement("summary");
        summary.textContent = "Detailed assessment";
        wrapper.appendChild(summary);

        details.forEach(function ([label, value]) {
            const paragraph = document.createElement("p");

            const strong = document.createElement("strong");
            strong.textContent = `${label}: `;

            paragraph.appendChild(strong);
            paragraph.appendChild(document.createTextNode(value));
            wrapper.appendChild(paragraph);
        });

        criticContent.appendChild(wrapper);
    }
}


// Update workflow status
function updateStatus(message) {
    statusMessage.textContent = message;
}


// =====================================
// 5. API REQUEST HELPER
// =====================================

async function sendRequest(endpoint, data) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });

    if (!response.ok) {
        throw new Error("Something went wrong with the API.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let buffer = "";
    let finalResult = null;

    while (true) {
        const { value, done } = await reader.read();

        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split("\n\n");
        buffer = events.pop();

        for (const event of events) {
            const line = event
                .split("\n")
                .find(line => line.startsWith("data: "));

            if (!line) continue;

            const eventData = JSON.parse(line.slice(6));

            if (eventData.type === "node_update") {
                const nodeMessages = {
                    input_node: "Understanding your request...",
                    manual_node: "Preparing manual workflow...",
                    autonomous_node: "Planning content strategy...",
                    research_node: "Researching your topic...",
                    analysis_node: "Analysing research...",
                    planner_node: "Planning your LinkedIn post...",
                    writer_node: "Writing your post...",
                    verification: "Verifying claims...",
                    critic_node: "Reviewing content quality...",
                    approval_node: "Waiting for your approval..."
                };

                loadingMessage.textContent =
                    nodeMessages[eventData.node] ||
                    `Working on: ${eventData.node}`;
                markProgress(eventData.node);
            }

            if (eventData.type === "final") {
                finalResult = eventData;
            }

            if (eventData.type === "error") {
                throw new Error(eventData.message);
            }
        }
    }

    if (!finalResult) {
        throw new Error("The streaming connection ended without a final result.");
    }

    return finalResult;
}

async function sendNormalRequest(endpoint, data) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });

    if (!response.ok) {
        throw new Error("Something went wrong with the API.");
    }

    return await response.json();
}
async function getNormalRequest(endpoint) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`);

    if (!response.ok) {
        throw new Error("Something went wrong with the API.");
    }

    return await response.json();
}


async function checkLinkedInConnection() {

    try {
        const response = await fetch(`${API_BASE_URL}/linkedin/profile`);

        if (!response.ok) {
            linkedinStatus.textContent = "Not connected";
            linkedinConnectBtn.textContent = "Connect LinkedIn";
            return;
        }

        const profile = await response.json();

        linkedinStatus.textContent =
            `Connected${profile.name ? ` as ${profile.name}` : ""}`;

        linkedinConnectBtn.textContent = "Reconnect LinkedIn";

    } catch (error) {

        linkedinStatus.textContent = "Unable to check connection";
        console.error("LinkedIn connection check failed:", error);
    }
}


linkedinConnectBtn.addEventListener("click", function () {

    window.location.href = `${API_BASE_URL}/auth/linkedin`;

});

// =====================================
// DOCUMENT MODE
// =====================================

function updateModeUI() {
    const isDocument = modeInput.value === "document";

    documentUpload.style.display = isDocument ? "block" : "none";

    topicLabel.textContent = isDocument
        ? "What should the post focus on?"
        : "What would you like to write about?";

    topicInput.placeholder = isDocument
        ? "Example: Write a post about the key findings in this file..."
        : "Example: Latest developments in Agentic AI...";
}

modeInput.addEventListener("change", updateModeUI);


documentFile.addEventListener("change", async function () {

    const file = documentFile.files[0];

    currentDocument = null;

    if (!file) {
        documentStatus.textContent = "No file uploaded yet.";
        return;
    }

    documentStatus.textContent = "Uploading and reading your file...";
    generateBtn.disabled = true;

    try {

        const formData = new FormData();
        formData.append("file", file);

        const response = await fetch(`${API_BASE_URL}/documents`, {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw new Error(error.detail || "Upload failed.");
        }

        currentDocument = await response.json();

        documentStatus.textContent =
            `Ready: ${currentDocument.filename} ` +
            `(${currentDocument.chunk_count} sections)`;

    } catch (error) {

        documentStatus.textContent = `Upload problem: ${error.message}`;

    } finally {

        generateBtn.disabled = false;
    }
});


// =====================================
// 6. GENERATE LINKEDIN POST
// =====================================

generateBtn.addEventListener("click", async function () {

    const topic = topicInput.value.trim();
    const mode = modeInput.value;

    if (!topic) {
        updateStatus("Please enter a topic first.");
        return;
    }
    if (mode === "document" && !currentDocument) {
        updateStatus("Please upload a file first.");
        return;
    }

    setReviewButtons(false);


    currentThreadId = null;

    generateBtn.disabled = true;

    displayPost("");
    displayCritique(null);
    displayResearch([]);

    workflowStatus.textContent = "Generating...";
    updateStatus("Your AI agent is working...");
    showLoading("Your AI agent is processing your request. Please wait...");

    try {

        const requestBody = {
            mode: mode,
            user_input: topic
        };

        if (mode === "document") {
            requestBody.document_id = currentDocument.document_id;
        }

        const result = await sendRequest("/run/stream", requestBody);

        currentThreadId = result.thread_id;
        localStorage.setItem("currentThreadId", currentThreadId);

        displayPost(result.post);
        displayCritique(result.critique);
        displayResearch(result.research_results);

        savePostToHistory(
            result.post,
            topicInput.value,
            modeInput.value,
            result.status || "generated"
        );

        workflowStatus.textContent = result.status || "Completed";

        if (result.status === "awaiting_approval") {

            setReviewButtons(true);

            updateStatus("Your post is ready for human review.");

        } else {

            updateStatus(
                `Workflow completed: ${result.status}`
            );
        }

    } catch (error) {

        updateStatus(`Error: ${error.message}`);
        workflowStatus.textContent = "Error";

    } finally {

        hideLoading();
    }
});


// =====================================
// 7. HANDLE HUMAN DECISIONS
// =====================================


async function submitDecision(decision) {

    if (!currentThreadId) {
        updateStatus("No active workflow found.");
        return;
    }

    setReviewButtons(false);

    updateStatus(`Submitting your ${decision} decision...`);

    try {

        const result = await sendNormalRequest("/decision", {

            thread_id: currentThreadId,

            decision: decision,

            feedback: feedbackInput.value.trim()
        });

        displayPost(result.post);
        displayCritique(result.critique);
        displayResearch(result.research_results);

        workflowStatus.textContent = result.status || "Completed";

        // Check whether the post was successfully published
        if (result.linkedin && result.linkedin.published) {

            updateStatus("Success! Your post has been published on LinkedIn.");

            feedbackInput.value = "";

        } else if (result.status === "awaiting_approval") {

            setReviewButtons(true);

            updateStatus("Your revised post is ready for another review.");

        } else {

            updateStatus(`Decision completed: ${result.status}`);

            feedbackInput.value = "";
        }

    } catch (error) {

        updateStatus(`Error: ${error.message}`);

        // Keep review controls available if the request failed.
        setReviewButtons(true);
    }
}


// =====================================
// 8. APPROVE, REVISE AND REJECT BUTTONS
// =====================================

approveBtn.addEventListener("click", function () {
    submitDecision("approve");
});

reviseBtn.addEventListener("click", function () {

    if (!feedbackInput.value.trim()) {
        updateStatus("Please enter feedback before requesting a revision.");
        return;
    }

    submitDecision("revise");
});

rejectBtn.addEventListener("click", function () {
    submitDecision("reject");
});


// =====================================
// 9. INITIAL APPLICATION STATE
// =====================================

setReviewButtons(false);
updateModeUI();
workflowStatus.textContent = "Waiting for content";
updateStatus("Ready to create your LinkedIn content.");

restoreWorkflow();
displayHistory();
checkLinkedInConnection();
// Sidebar navigation
// Sidebar navigation

function setActiveLink(activeLink) {
    dashboardLink.classList.remove("active");
    createLink.classList.remove("active");
    historyLink.classList.remove("active");

    activeLink.classList.add("active");
}

dashboardLink.addEventListener("click", function (event) {
    event.preventDefault();
    setActiveLink(dashboardLink);

    document.getElementById("dashboard-section").scrollIntoView({
        behavior: "smooth"
    });
});

createLink.addEventListener("click", function (event) {
    event.preventDefault();
    setActiveLink(createLink);

    document.getElementById("create-section").scrollIntoView({
        behavior: "smooth"
    });
});

historyLink.addEventListener("click", function (event) {
    event.preventDefault();
    setActiveLink(historyLink);

    displayHistory();

    document.getElementById("history-section").scrollIntoView({
        behavior: "smooth"
    });
});