"""Draft registry companion; never weakens the operational TemplateRegistry."""
import re


class DraftRegistry:
    def __init__(self, data):
        if data.get("schemaVersion")!="experimental-layout-registry/1":
            raise ValueError("Unsupported experimental registry")
        self.entries={}
        for entry in data["templates"]:
            identifier=entry["id"]
            if identifier in self.entries or not re.fullmatch(r"[a-z0-9-]{1,80}",identifier):
                raise ValueError("Invalid/duplicate identifier")
            if entry["side"] not in ("front","back") or not entry["family"]:
                raise ValueError("Separate family and side required")
            if not isinstance(entry["version"],str) or not 1<=len(entry["version"])<=20:
                raise ValueError("Version string required")
            if entry["verificationStatus"] not in ("draft","owner_confirmed","validated"):
                raise ValueError("Invalid verification status")
            if entry.get("operationalEnabled") is not False:
                raise ValueError("Experimental templates must be operationally disabled")
            width,height=entry["canonicalDimensions"]
            if type(width) is not int or type(height) is not int or min(width,height)<64:
                raise ValueError("Invalid canonical dimensions")
            if abs(entry["canvasAspectRatio"]-width/height)>1e-8:
                raise ValueError("Canvas aspect mismatch")
            self.entries[identifier]=entry

    def lookup(self,identifier,operational=False):
        if operational:
            raise PermissionError("Experimental registry cannot activate operational extraction")
        return self.entries.get(identifier)

    def candidates(self,side):
        return [v for v in self.entries.values() if v["side"]==side]
