from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.core.psuedo.parser import parse_pseudocode
from app.core.python.parser import parse_python
from app.core.generators.to_python import generate_python
from app.core.generators.to_pseudo import generate_pseudocode
from app.core.generators.to_flowchart import generate_flowchart

app = FastAPI(title="Pseudocode Translator", version="0.5.0")


class PseudoRequest(BaseModel):
    pseudocode: str


class PythonRequest(BaseModel):
    python: str


class ConvertPythonResponse(BaseModel):
    python: str


class ConvertPseudoResponse(BaseModel):
    pseudocode: str


class ConvertFlowchartResponse(BaseModel):
    dot: str
    svg: str | None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/convert/pseudo-to-python", response_model=ConvertPythonResponse)
def pseudo_to_python(req: PseudoRequest):
    try:
        ast_program = parse_pseudocode(req.pseudocode)
        py_code = generate_python(ast_program)
        return ConvertPythonResponse(python=py_code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal error while converting pseudocode.")


@app.post("/convert/pseudo-to-flowchart", response_model=ConvertFlowchartResponse)
def pseudo_to_flowchart(req: PseudoRequest):
    try:
        ast_program = parse_pseudocode(req.pseudocode)
        dot, svg = generate_flowchart(ast_program)
        return ConvertFlowchartResponse(dot=dot, svg=svg)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal error while generating flowchart.")


@app.post("/convert/python-to-pseudo", response_model=ConvertPseudoResponse)
def python_to_pseudo(req: PythonRequest):
    try:
        ast_program = parse_python(req.python)
        pseudo = generate_pseudocode(ast_program)
        return ConvertPseudoResponse(pseudocode=pseudo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal error while converting python.")
