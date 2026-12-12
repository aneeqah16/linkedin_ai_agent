
from dotenv import load_dotenv

load_dotenv()

import json
import os
import secrets
from contextlib import asynccontextmanager
from urllib.parse import urlencode
from uuid import uuid4

import httpx

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel

from langgraph.types import Command

from linkedin_ai_agent.graph.workflow import create_graph
from linkedin_ai_agent.publishing_store import (
    initialize_publish_store,
    claim_publish_attempt,
    mark_published,
    mark_uncertain,
    mark_failed
)
from datetime import datetime, timedelta, timezone

from linkedin_ai_agent.linkedin_auth_store import (
    initialize_auth_store,
    save_linkedin_auth,
    get_linkedin_auth
)
from fastapi.concurrency import run_in_threadpool

from linkedin_ai_agent.document_store import initialize_document_store, get_document
from linkedin_ai_agent.documents import MAX_FILE_BYTES, UnsupportedDocument
from linkedin_ai_agent.ingestion import ingest_document

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5500")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500"
    ).split(",")
]

# Must match the redirect URL registered in the LinkedIn developer portal
LINKEDIN_REDIRECT_URI = f"{API_BASE_URL}/auth/linkedin/callback"

LINKEDIN_AUTH_URL = (
    "https://www.linkedin.com/oauth/v2/authorization"
)

LINKEDIN_TOKEN_URL = (
    "https://www.linkedin.com/oauth/v2/accessToken"
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class RunRequest(BaseModel):
    mode: str
    user_input: str
    thread_id: str | None = None
    document_id: str | None = None


class DecisionRequest(BaseModel):
    thread_id: str
    decision: str
    feedback: str = ""


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_publish_store()
    initialize_auth_store()
    initialize_document_store()

    graph, conn = create_graph()
    app.state.graph = graph

    # Restore saved LinkedIn credentials
    auth = get_linkedin_auth()

    if auth:
        expires_at = auth["expires_at"]

        if expires_at and expires_at > datetime.now(timezone.utc):
            app.state.linkedin_access_token = auth["access_token"]
            app.state.linkedin_member_id = auth["member_id"]
            app.state.linkedin_token_expires_at = expires_at

            print("LinkedIn credentials restored successfully.")
        else:
            print("Saved LinkedIn token has expired or has no expiry.")

    app.state.linkedin_oauth_states = set()

    try:
        yield
    finally:
        conn.close()


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="LinkedIn AI Content Agent API",
    description="AI-powered LinkedIn content generation agent",
    version="1.0.0",
    lifespan=lifespan
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# HELPER: FORMAT GRAPH RESPONSE
# --------------------------------------------------

def format_graph_response(thread_id: str, result: dict):

    # Check for human approval interrupt
    if "__interrupt__" in result:

        interrupt_data = result["__interrupt__"][0].value

        return {
            "thread_id": thread_id,
            "status": "awaiting_approval",
            "post": interrupt_data.get("post"),
            "critique": interrupt_data.get("critique"),
            "research_results": result.get(
                "research_results", []
            )
        }

    # Normal workflow response
    return {
        "thread_id": thread_id,
        "status": result.get("workflow_status"),
        "post": result.get("generated_post"),
        "critique": result.get("critique"),
        "approval_status": result.get("approval_status"),
        "terminal_outcome": result.get("terminal_outcome"),
        "error_message": result.get("error_message"),
        "research_results": result.get(
            "research_results", []
        )
    }


# --------------------------------------------------
# LINKEDIN OAUTH: LOGIN
# --------------------------------------------------

@app.get("/auth/linkedin")
def linkedin_login():

    client_id = os.getenv("LINKEDIN_CLIENT_ID")

    if not client_id:
        raise HTTPException(
            status_code=500,
            detail="LINKEDIN_CLIENT_ID is not configured."
        )

    state = secrets.token_urlsafe(32)

    app.state.linkedin_oauth_states.add(state)

    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "state": state,
        "scope": "openid profile w_member_social",
    }

    authorization_url = (
        LINKEDIN_AUTH_URL + "?" + urlencode(params)
    )

    return RedirectResponse(authorization_url)


# --------------------------------------------------
# LINKEDIN OAUTH: CALLBACK
# --------------------------------------------------

@app.get("/auth/linkedin/callback")
async def linkedin_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None
):

    if error:
        raise HTTPException(
            status_code=400,
            detail=f"LinkedIn authorization failed: {error}"
        )

    if not code or not state:
        raise HTTPException(
            status_code=400,
            detail="Missing authorization code or state."
        )

    # Validate OAuth state
    pending_states = app.state.linkedin_oauth_states

    if state not in pending_states:
        raise HTTPException(
            status_code=401,
            detail="Invalid OAuth state."
        )

    # Consume the state after successful validation
    pending_states.remove(state)

    client_id = os.getenv("LINKEDIN_CLIENT_ID")
    client_secret = os.getenv("LINKEDIN_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise HTTPException(
            status_code=500,
            detail="LinkedIn OAuth credentials are not configured."
        )

    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": LINKEDIN_REDIRECT_URI,
        "client_id": client_id,
        "client_secret": client_secret,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                LINKEDIN_TOKEN_URL,
                data=token_data,
                headers={
                    "Content-Type":
                    "application/x-www-form-urlencoded"
                }
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to LinkedIn token service."
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="LinkedIn token exchange failed."
        )

    token_response = response.json()

    access_token = token_response.get("access_token")

    if not access_token:
        raise HTTPException(
            status_code=502,
            detail="LinkedIn did not return an access token."
        )

    # Calculate token expiry
    expires_in = token_response.get("expires_in")

    if not expires_in:
        raise HTTPException(
            status_code=502,
            detail="LinkedIn did not return token expiry information."
        )

    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=int(expires_in)
    )

    # Save encrypted credentials in PostgreSQL
    save_linkedin_auth(
        access_token=access_token,
        member_id=None,
        expires_at=expires_at
    )

    # Keep credentials available during the current application session
    app.state.linkedin_access_token = access_token
    app.state.linkedin_member_id = None
    app.state.linkedin_token_expires_at = expires_at
    

    return RedirectResponse(url=FRONTEND_URL)


# --------------------------------------------------
# LINKEDIN PROFILE
# --------------------------------------------------

@app.get("/linkedin/profile")
async def get_linkedin_profile():

    access_token = getattr(
        app.state,
        "linkedin_access_token",
        None
    )

    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="LinkedIn is not connected. Please authorize first."
        )

    profile_url = "https://api.linkedin.com/v2/userinfo"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.get(
                profile_url,
                headers=headers
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to LinkedIn."
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail="Could not retrieve LinkedIn profile."
        )

    profile = response.json()
    member_id = profile.get("sub")

    if not member_id:
        raise HTTPException(
            status_code=502,
            detail="LinkedIn profile did not return a member ID."
        )

    # Save the member ID alongside the existing token
    save_linkedin_auth(
        access_token=access_token,
        member_id=member_id,
        expires_at=getattr(
            app.state,
            "linkedin_token_expires_at",
            None
        )
    )

    app.state.linkedin_member_id = member_id

    return {
        "member_id": profile.get("sub"),
        "name": profile.get("name"),
        "given_name": profile.get("given_name"),
        "family_name": profile.get("family_name"),
        "picture": profile.get("picture")
    }
class LinkedInRejectedPost(HTTPException):
    """LinkedIn clearly refused the post, so nothing was published."""

# --------------------------------------------------
# LINKEDIN POST PUBLISHING
# --------------------------------------------------
async def publish_to_linkedin(text: str):

    access_token = getattr(
        app.state,
        "linkedin_access_token",
        None
    )

    member_id = getattr(
        app.state,
        "linkedin_member_id",
        None
    )

    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="LinkedIn is not connected. Please authorize first."
        )

    if not member_id:
        raise HTTPException(
            status_code=400,
            detail="LinkedIn profile not retrieved. Call GET /linkedin/profile first."
        )
    # Check whether the LinkedIn access token has expired
    expires_at = getattr(
        app.state,
        "linkedin_token_expires_at",
        None
    )

    if (
        not expires_at
        or expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=401,
            detail="LinkedIn access token has expired. Please authorize again."
        )

    author_urn = f"urn:li:person:{member_id}"

    post_url = "https://api.linkedin.com/rest/posts"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Linkedin-Version": "202611",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json"
    }

    post_data = {
        "author": author_urn,
        "commentary": text,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": []
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.post(
                post_url,
                headers=headers,
                json=post_data
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to LinkedIn."
        )
    if response.status_code != 201:
        # A 4xx answer means LinkedIn refused the post, so nothing was published.
        # Anything else (like a 5xx) leaves us unsure whether it went through.
        error_type = (
            LinkedInRejectedPost
            if 400 <= response.status_code < 500
            else HTTPException
        )

        raise error_type(
            status_code=502,
            detail={
                "linkedin_status": response.status_code,
                "linkedin_response": response.text
            }
        )

    return {
        "message": "LinkedIn post published successfully!",
        "published": True,
        "post_id": response.headers.get("x-restli-id"),
        "author": author_urn
    }

# --------------------------------------------------
# HOME ROUTE
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "LinkedIn AI Content Agent API is running!"
    }

@app.post("/documents")
def upload_document(file: UploadFile):
    """Read an uploaded file, embed it, and store it for later use."""

    data = file.file.read(MAX_FILE_BYTES + 1)

    try:
        return ingest_document(file.filename or "upload", data)

    except UnsupportedDocument as error:
        raise HTTPException(status_code=400, detail=str(error))

def build_initial_state(request: RunRequest) -> dict:
    """Build the starting graph state, checking any uploaded document exists."""

    initial_state = {
        "mode": request.mode,
        "user_input": request.user_input,
    }

    if request.mode == "document":
        if not request.document_id or get_document(request.document_id) is None:
            raise HTTPException(
                status_code=400,
                detail="Unknown or missing document. Upload the file first."
            )

        initial_state["document_id"] = request.document_id

    return initial_state
# --------------------------------------------------
# RUN AGENT
# --------------------------------------------------

@app.post("/run")
def run_agent(request: RunRequest):

    thread_id = request.thread_id or str(uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    initial_state = build_initial_state(request)

    print("INITIAL STATE:", initial_state)

    try:

        result = app.state.graph.invoke(
            initial_state,
            config=config
        )

        return format_graph_response(
            thread_id,
            result
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(error)}"
        )


# --------------------------------------------------
# HUMAN APPROVAL / REVISION + LINKEDIN PUBLISHING
# --------------------------------------------------


@app.post("/decision")
async def make_decision(request: DecisionRequest):

    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }

    try:
        resume_data = {
            "decision": request.decision,
            "feedback": request.feedback
        }

        result = await run_in_threadpool(
            app.state.graph.invoke,
            Command(resume=resume_data),
            config=config
        )

        response = format_graph_response(
            request.thread_id,
            result
        )

        # Publish only after explicit human approval
        if (
            result.get("approval_status") == "approve"
            and result.get("terminal_outcome") == "approved"
        ):

            post_text = result.get("generated_post")

            if not post_text:
                raise HTTPException(
                    status_code=500,
                    detail="Approved post content is missing."
                )

            # Check LinkedIn access token
            if not getattr(app.state, "linkedin_access_token", None):
                raise HTTPException(
                    status_code=401,
                    detail="LinkedIn is not connected."
                )

            # Check LinkedIn member ID
            if not getattr(app.state, "linkedin_member_id", None):
                raise HTTPException(
                    status_code=400,
                    detail="LinkedIn profile not retrieved."
                )

            # Check token expiry BEFORE claiming publishing attempt
            expires_at = getattr(
                app.state,
                "linkedin_token_expires_at",
                None
            )

            if (
                not expires_at
                or expires_at <= datetime.now(timezone.utc)
            ):
                raise HTTPException(
                    status_code=401,
                    detail=(
                        "LinkedIn access token has expired. "
                        "Please authorize again."
                    )
                )

            # Claim this workflow before publishing
            if not claim_publish_attempt(request.thread_id):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "A publishing attempt already exists for this workflow. "
                        "Check LinkedIn before trying again."
                    )
                )

            try:
                linkedin_result = await publish_to_linkedin(post_text)

                mark_published(
                    request.thread_id,
                    linkedin_result.get("post_id")
                )
            except LinkedInRejectedPost:
                # LinkedIn clearly refused it, so nothing was published
                mark_failed(request.thread_id)
                raise

            except Exception:
                mark_uncertain(request.thread_id)
                raise

            response["linkedin"] = linkedin_result
            response["status"] = "published"

        return response

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )

# --------------------------------------------------
# STREAMING AGENT EXECUTION (SSE)
# --------------------------------------------------

@app.post("/run/stream")
def run_agent_stream(request: RunRequest):

    thread_id = request.thread_id or str(uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    initial_state = build_initial_state(request)

    def generate_events():

        try:

            # Stream individual graph node updates
            for chunk in app.state.graph.stream(
                initial_state,
                config=config,
                stream_mode="updates"
            ):

                for node_name, node_update in chunk.items():

                    event_data = {
                        "type": "node_update",
                        "node": node_name,
                        "update": node_update,
                        "thread_id": thread_id
                    }

                    yield (
                        f"data: {json.dumps(event_data, default=str)}\n\n"
                    )

            # Retrieve latest persisted state
            snapshot = app.state.graph.get_state(config)

            state = snapshot.values or {}

            interrupts = getattr(
                snapshot,
                "interrupts",
                ()
            ) or ()

            # Check for pending human approval
            if interrupts:

                interrupt_data = interrupts[0].value

                final_result = {
                    "type": "final",
                    "thread_id": thread_id,
                    "status": "awaiting_approval",
                    "post": interrupt_data.get("post"),
                    "critique": interrupt_data.get("critique"),
                    "research_results": state.get(
                        "research_results", []
                    )
                }

            else:

                final_result = {
                    "type": "final",
                    "thread_id": thread_id,
                    "status": state.get("workflow_status"),
                    "post": state.get("generated_post"),
                    "critique": state.get("critique"),
                    "approval_status": state.get(
                        "approval_status"
                    ),
                    "terminal_outcome": state.get(
                        "terminal_outcome"
                    ),
                    "error_message": state.get(
                        "error_message"
                    ),
                    "research_results": state.get(
                        "research_results", []
                    )
                }

            # Send final workflow result
            yield (
                f"data: {json.dumps(final_result, default=str)}\n\n"
            )

        except Exception as error:

            error_data = {
                "type": "error",
                "message": str(error),
                "thread_id": thread_id
            }

            yield (
                f"data: {json.dumps(error_data)}\n\n"
            )

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# --------------------------------------------------
# GET WORKFLOW STATUS
# --------------------------------------------------

@app.get("/workflow/{thread_id}")
def get_workflow(thread_id: str):

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:

        snapshot = app.state.graph.get_state(config)

        state = snapshot.values or {}

        if not state:

            raise HTTPException(
                status_code=404,
                detail="Workflow not found."
            )

        interrupts = getattr(
            snapshot,
            "interrupts",
            ()
        ) or ()

        # Check for pending human approval
        if interrupts:

            interrupt_data = interrupts[0].value

            post = interrupt_data.get("post")
            critique = interrupt_data.get("critique")

        else:

            post = state.get("generated_post")
            critique = state.get("critique")

        return {
            "thread_id": thread_id,
            "status": state.get("workflow_status"),
            "post": post,
            "critique": critique,
            "approval_status": state.get("approval_status"),
            "terminal_outcome": state.get("terminal_outcome"),
            "research_results": state.get(
                "research_results", []
            ),
            "has_pending_approval": bool(interrupts)
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve workflow: {str(error)}"
        )
