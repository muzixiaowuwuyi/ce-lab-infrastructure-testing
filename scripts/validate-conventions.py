#!/usr/bin/env python3
import json
import sys
import re
import subprocess

def main():
    errors = 0
    print("=== Terraform Convention Validation (JSON Based) ===")

    # 1. Automatically generate json plan locally to avoid manual operations
    try:
        subprocess.run(["terraform", "plan", "-out=tfplan", "-input=false"], check=True, capture_output=True)
        result = subprocess.run(["terraform", "show", "-json", "tfplan"], check=True, capture_output=True, text=True)
        plan = json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to generate or parse Terraform plan: {e.stderr}")
        sys.exit(1)
    finally:
        # Clean up temporary binary plan file
        subprocess.run(["rm", "-f", "tfplan"])

    # 2. Extract all resource changes
    resource_changes = plan.get("resource_changes", [])
    
    print("\nChecking resource naming and tags...")
    for resource in resource_changes:
        r_type = resource.get("type")
        r_name = resource.get("name")
        address = resource.get("address")
        
        # Get attributes after change (the values configured in our code)
        change_after = resource.get("change", {}).get("after", {}) or {}
        
        # --- Check 1: Naming Convention (lowercase + underscores) ---
        if not re.match(r"^[a-z][a-z0-9_]+$", r_name):
            print(f"  FAIL: Resource '{address}' name '{r_name}' must be lowercase with underscores.")
            errors += 1
        else:
            print(f"  PASS: Naming for '{address}'")

        # --- Check 2: Required Tags ---
        # Only check resources that support tags (e.g., aws_s3_bucket or aws_dynamodb_table)
        if "tags" in change_after or r_type in ["aws_s3_bucket", "aws_dynamodb_table"]:
            tags = change_after.get("tags", {}) or {}
            required_tags = ["Name", "Environment", "ManagedBy", "CostCenter"]
            
            for tag in required_tags:
                if tag not in tags:
                    print(f"  FAIL: Resource '{address}' is missing required tag '{tag}'.")
                    errors += 1
                elif not tags[tag]:
                    print(f"  FAIL: Resource '{address}' tag '{tag}' cannot be empty.")
                    errors += 1

    # --- Summary Output ---
    print("\n=== Results ===")
    if errors > 0:
        print(f"FAILED: {errors} convention violation(s) found.")
        sys.exit(1)
    else:
        print("PASSED: All convention checks passed.")
        sys.exit(0)

if __name__ == "__main__":
    main()