import hmac
import json
from typing import Any, Dict

from fastapi import APIRouter, Depends, Request, HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.crud.patient import (
    find_patient_by_phone,
    find_patient_by_identity,
    create_patient,
    update_patient,
    get_patient_by_id,
)
from app.schemas.patient import (
    PatientCreate,
    PatientUpdate,
    PatientCreateWebhook,
    PatientUpdateWebhook,
)
from app.utils.logger import logger


router = APIRouter(
    prefix="/webhook/vapi",
    tags=["Voice Webhook"],
)


# ============================================================
# VAPI AUTHENTICATION
# ============================================================

def verify_vapi_auth(request: Request):
    """
    Validate Vapi Webhook Secret Token if configured in environment settings.
    Normalizes headers, strips 'Bearer ' prefix, whitespace, and quotes.
    Allows requests through if no secret is configured in .env (Development mode).
    """
    expected_secret = (settings.VAPI_SECRET_TOKEN or "").strip().strip("\"'")

    # If no secret is configured in .env, allow in development
    if not expected_secret:
        return True

    secret_header = (
        request.headers.get("x-vapi-secret")
        or request.headers.get("authorization")
        or ""
    )

    if not secret_header:
        logger.warning("Vapi webhook call rejected: Missing authentication header.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Missing Vapi webhook secret authentication token."
        )

    incoming_token = secret_header.strip()
    if incoming_token.lower().startswith("bearer "):
        incoming_token = incoming_token[7:]
    incoming_token = incoming_token.strip().strip("\"'")

    if not hmac.compare_digest(incoming_token, expected_secret):
        logger.warning("Vapi webhook call rejected: Invalid secret token.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Invalid Vapi webhook secret token."
        )
    return True


# ============================================================
# CHECK EXISTING PATIENT
# ============================================================

def handle_check_existing_patient(
    db: Session,
    args: Dict[str, Any],
) -> Dict[str, Any]:

    phone_number = args.get("phone_number")

    if not phone_number:
        return {
            "found": False,
            "message": "No phone number provided.",
        }

    existing = find_patient_by_phone(
        db,
        phone_number,
    )

    if existing:

        return {
            "found": True,
            "patient_id": str(existing.patient_id),
            "first_name": existing.first_name,
            "last_name": existing.last_name,
            "date_of_birth": existing.date_of_birth,
            "message": (
                f"Found existing patient record for "
                f"{existing.first_name} {existing.last_name}."
            ),
        }

    return {
        "found": False,
        "message": (
            f"No existing patient record found for "
            f"phone number {phone_number}."
        ),
    }


# ============================================================
# CREATE PATIENT
# ============================================================

def handle_create_patient_record(
    db: Session,
    args: Dict[str, Any],
) -> Dict[str, Any]:

    # --------------------------------------------------------
    # 1. Require caller confirmation
    # --------------------------------------------------------

    if not args.get("caller_confirmed"):

        logger.warning(
            "Creation rejected: Explicit caller confirmation "
            "missing or False."
        )

        return {
            "success": False,
            "error": (
                "Explicit caller confirmation is required "
                "before patient registration can be saved. "
                "Please read back all details to the caller "
                "and obtain explicit confirmation."
            ),
        }

    # --------------------------------------------------------
    # 2. Check duplicate by phone
    # --------------------------------------------------------

    phone_number = args.get("phone_number")

    if phone_number:

        existing = find_patient_by_phone(
            db,
            phone_number,
        )

        if existing:

            logger.info(
                f"Creation rejected: Patient already exists "
                f"with phone {phone_number} "
                f"({existing.patient_id})"
            )

            return {
                "success": False,
                "error": (
                    f"A patient record for phone number "
                    f"{phone_number} already exists "
                    f"({existing.first_name} "
                    f"{existing.last_name}). "
                    f"Please use update_patient_record instead."
                ),
                "patient_id": str(existing.patient_id),
            }

    # --------------------------------------------------------
    # 3. Check duplicate by identity
    # --------------------------------------------------------

    first_name = args.get("first_name")
    last_name = args.get("last_name")
    date_of_birth = args.get("date_of_birth")

    if first_name and last_name and date_of_birth:

        existing_identity = find_patient_by_identity(
            db,
            first_name,
            last_name,
            date_of_birth,
        )

        if existing_identity:

            logger.info(
                f"Creation rejected: Patient identity already "
                f"exists ({existing_identity.patient_id})"
            )

            return {
                "success": False,
                "error": (
                    f"A patient record for "
                    f"{first_name} {last_name} "
                    f"born on {date_of_birth} "
                    f"already exists in the system."
                ),
                "patient_id": str(
                    existing_identity.patient_id
                ),
            }

    # --------------------------------------------------------
    # 4. Validate and create patient
    # --------------------------------------------------------

    try:

        webhook_in = PatientCreateWebhook(
            **args
        )

        patient_data = webhook_in.model_dump(
            exclude={"caller_confirmed"}
        )

        patient_in = PatientCreate(
            **patient_data
        )

        patient = create_patient(
            db,
            patient_in,
        )

        logger.info(
            f"Successfully created patient "
            f"{patient.patient_id}"
        )

        return {
            "success": True,
            "patient_id": str(patient.patient_id),
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "message": (
                f"Successfully registered patient "
                f"{patient.first_name} "
                f"{patient.last_name} "
                f"with ID {patient.patient_id}."
            ),
        }

    except ValidationError as ve:

        error_msgs = "; ".join(
            [
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}"
                for e in ve.errors()
            ]
        )

        logger.warning(
            f"Webhook create patient validation failed: "
            f"{error_msgs}"
        )

        return {
            "success": False,
            "error": (
                f"Validation error: {error_msgs}"
            ),
        }

    except Exception as e:

        logger.exception(
            "Error creating patient in webhook."
        )

        return {
            "success": False,
            "error": (
                f"Database write error: {str(e)}"
            ),
        }


# ============================================================
# UPDATE PATIENT
# ============================================================

def handle_update_patient_record(
    db: Session,
    args: Dict[str, Any],
) -> Dict[str, Any]:

    # --------------------------------------------------------
    # 1. Require caller confirmation
    # --------------------------------------------------------

    if not args.get("caller_confirmed"):

        logger.warning(
            "Update rejected: Explicit caller confirmation "
            "missing or False."
        )

        return {
            "success": False,
            "error": (
                "Explicit caller confirmation is required "
                "before patient updates can be saved."
            ),
        }

    # --------------------------------------------------------
    # 2. Get patient ID
    # --------------------------------------------------------

    patient_id = args.get("patient_id")

    if not patient_id:

        return {
            "success": False,
            "error": "Missing patient_id for update.",
        }

    # --------------------------------------------------------
    # 3. Find patient
    # --------------------------------------------------------

    db_patient = get_patient_by_id(
        db,
        patient_id,
    )

    if not db_patient:

        return {
            "success": False,
            "error": (
                f"Patient with ID '{patient_id}' "
                f"not found."
            ),
        }

    # --------------------------------------------------------
    # 4. Validate and update
    # --------------------------------------------------------

    try:

        webhook_in = PatientUpdateWebhook(
            **args
        )

        update_data = webhook_in.model_dump(
            exclude={
                "patient_id",
                "caller_confirmed",
            },
            exclude_unset=True,
        )

        patient_in = PatientUpdate(
            **update_data
        )

        updated = update_patient(
            db,
            db_patient,
            patient_in,
        )

        logger.info(
            f"Successfully updated patient "
            f"{updated.patient_id}"
        )

        return {
            "success": True,
            "patient_id": str(updated.patient_id),
            "first_name": updated.first_name,
            "last_name": updated.last_name,
            "message": (
                f"Successfully updated record for "
                f"{updated.first_name} "
                f"{updated.last_name}."
            ),
        }

    except ValidationError as ve:

        error_msgs = "; ".join(
            [
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}"
                for e in ve.errors()
            ]
        )

        logger.warning(
            f"Webhook update validation failed: "
            f"{error_msgs}"
        )

        return {
            "success": False,
            "error": (
                f"Validation error: {error_msgs}"
            ),
        }

    except Exception as e:

        logger.exception(
            "Error updating patient in webhook."
        )

        return {
            "success": False,
            "error": (
                f"Database update error: {str(e)}"
            ),
        }


# ============================================================
# VAPI WEBHOOK
# ============================================================

@router.post("")
async def vapi_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Vapi function-calling webhook handler.

    Supports:
    - check_existing_patient
    - create_patient_record
    - update_patient_record

    Also supports direct simulator/testing payloads.
    """

    # --------------------------------------------------------
    # 1. Verify authentication
    # --------------------------------------------------------

    verify_vapi_auth(request)

    # --------------------------------------------------------
    # 2. Read JSON body safely
    # --------------------------------------------------------

    try:

        body = await request.json()

    except json.JSONDecodeError:

        logger.warning(
            "Vapi webhook received empty or invalid JSON body."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Request body must contain valid JSON."
            ),
        )

    except Exception as e:

        logger.exception(
            "Unable to read Vapi webhook request body."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unable to read request body: {str(e)}"
            ),
        )

    logger.info(
        f"Received Vapi webhook payload: {body}"
    )

    # --------------------------------------------------------
    # 3. Extract tool calls
    # --------------------------------------------------------

    results = []

    message = body.get(
        "message",
        {},
    )

    tool_calls = message.get(
        "toolCalls",
        [],
    )

    # --------------------------------------------------------
    # 4. Direct fallback for testing
    #
    # Example:
    #
    # {
    #   "name": "check_existing_patient",
    #   "arguments": {
    #       "phone_number": "2125550123"
    #   }
    # }
    # --------------------------------------------------------

    if not tool_calls and "function" in body:

        tool_calls = [
            {
                "id": body.get(
                    "id",
                    "sim_call",
                ),
                "function": body.get(
                    "function"
                ),
            }
        ]

    elif not tool_calls and "name" in body:

        tool_calls = [
            {
                "id": "sim_call",
                "function": {
                    "name": body.get(
                        "name"
                    ),
                    "arguments": body.get(
                        "arguments",
                        {},
                    ),
                },
            }
        ]

    # --------------------------------------------------------
    # 5. Handle non-tool Vapi events
    # --------------------------------------------------------

    if not tool_calls:

        event_type = message.get(
            "type",
            "unknown",
        )

        logger.info(
            f"Vapi non-tool event received: "
            f"{event_type}"
        )

        return {
            "status": "ok",
            "event": event_type,
        }

    # --------------------------------------------------------
    # 6. Execute tool calls
    # --------------------------------------------------------

    for tool_call in tool_calls:

        tool_call_id = tool_call.get(
            "id",
            "",
        )

        function_data = tool_call.get(
            "function",
            {},
        )

        if not isinstance(
            function_data,
            dict,
        ):
            logger.warning(
                "Invalid function data received."
            )

            results.append(
                {
                    "toolCallId": tool_call_id,
                    "result": {
                        "success": False,
                        "error": (
                            "Invalid function data."
                        ),
                    },
                }
            )

            continue

        func_name = function_data.get(
            "name"
        )

        args = function_data.get(
            "arguments",
            {},
        )

        # ----------------------------------------------------
        # 7. Arguments may arrive as JSON string
        # ----------------------------------------------------

        if isinstance(args, str):

            try:

                args = json.loads(args)

            except json.JSONDecodeError:

                logger.warning(
                    f"Invalid JSON arguments for "
                    f"tool '{func_name}'."
                )

                results.append(
                    {
                        "toolCallId": tool_call_id,
                        "result": {
                            "success": False,
                            "error": (
                                "Tool arguments contain "
                                "invalid JSON."
                            ),
                        },
                    }
                )

                continue

        # ----------------------------------------------------
        # 8. Validate arguments are an object
        # ----------------------------------------------------

        if not isinstance(args, dict):

            results.append(
                {
                    "toolCallId": tool_call_id,
                    "result": {
                        "success": False,
                        "error": (
                            "Tool arguments must be "
                            "a JSON object."
                        ),
                    },
                }
            )

            continue

        logger.info(
            f"Executing tool call '{func_name}' "
            f"with args: {args}"
        )

        # ----------------------------------------------------
        # 9. Execute correct function
        # ----------------------------------------------------

        try:

            if func_name == "check_existing_patient":

                res = handle_check_existing_patient(
                    db,
                    args,
                )

            elif func_name == "create_patient_record":

                res = handle_create_patient_record(
                    db,
                    args,
                )

            elif func_name == "update_patient_record":

                res = handle_update_patient_record(
                    db,
                    args,
                )

            else:

                logger.warning(
                    f"Unknown Vapi function: "
                    f"{func_name}"
                )

                res = {
                    "success": False,
                    "error": (
                        f"Unknown function tool name: "
                        f"{func_name}"
                    ),
                }

        except Exception as e:

            logger.exception(
                f"Unexpected error executing "
                f"tool '{func_name}'."
            )

            res = {
                "success": False,
                "error": (
                    f"Unexpected webhook error: "
                    f"{str(e)}"
                ),
            }

        # ----------------------------------------------------
        # 10. Add result
        # ----------------------------------------------------

        results.append(
            {
                "toolCallId": tool_call_id,
                "result": res,
            }
        )

    # --------------------------------------------------------
    # 11. Return Vapi-compatible response
    # --------------------------------------------------------

    return {
        "results": results
    }