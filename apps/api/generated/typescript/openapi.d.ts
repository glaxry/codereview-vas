/* Generated from apps/api/openapi.json; do not edit. */
export interface paths {
    "/api/v2/artifacts/{artifact_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Download Artifact */
        get: operations["downloadArtifact"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Review */
        post: operations["createReview"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Review */
        get: operations["getReview"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Stream Events */
        get: operations["streamReviewEvents"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/issues": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Issues */
        get: operations["listReviewIssues"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/issues/{issue_id}:approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Issue */
        post: operations["approveIssue"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/issues/{issue_id}:reject": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Reject Issue */
        post: operations["rejectIssue"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/patches": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Patches */
        get: operations["listPatchCandidates"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/report": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Report */
        get: operations["getReviewReport"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}/verifications": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Verifications */
        get: operations["listVerifications"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}:cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cancel Review */
        post: operations["cancelReview"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/reviews/{task_id}:retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Retry Review */
        post: operations["retryReview"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v2/webhooks/github": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Github Webhook */
        post: operations["ingestGitHubWebhook"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/ready": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Readiness */
        get: operations["readiness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/version": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Version */
        get: operations["version"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * ArtifactId
         * Format: uuid
         */
        ArtifactId: string;
        /**
         * ArtifactKind
         * @enum {string}
         */
        ArtifactKind: "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
        /** ArtifactRef */
        ArtifactRef: {
            artifact_id: components["schemas"]["ArtifactId"];
            /** Content Hash */
            content_hash: string;
            kind: components["schemas"]["ArtifactKind"];
            /** Media Type */
            media_type: string;
            sensitivity: components["schemas"]["Sensitivity"];
            /** Size Bytes */
            size_bytes: number;
            tenant_id: components["schemas"]["TenantId"];
        };
        /** Budget */
        Budget: {
            /** Max Cost Microusd */
            max_cost_microusd: number;
            /** Max Model Tokens */
            max_model_tokens: number;
            /** Max Tool Calls */
            max_tool_calls: number;
            /** Timeout Seconds */
            timeout_seconds: number;
        };
        /** CancelReviewRequest */
        CancelReviewRequest: {
            /** Reason */
            reason: string;
        };
        /**
         * CandidateId
         * Format: uuid
         */
        CandidateId: string;
        /**
         * CheckKind
         * @enum {string}
         */
        CheckKind: "patch_apply" | "syntax" | "build" | "static_analysis" | "existing_tests" | "regression_tests" | "coverage" | "diff_coverage" | "dependency_scan" | "secret_scan" | "sbom" | "static_security" | "touched_mutation" | "property_test" | "differential_test" | "flaky_rerun";
        /** CheckResult */
        CheckResult: {
            /** Check Id */
            check_id: string;
            /** Duration Ms */
            duration_ms: number;
            /** Exit Code */
            exit_code?: number | null;
            failure_kind?: components["schemas"]["VerificationFailureKind"] | null;
            kind: components["schemas"]["CheckKind"];
            output?: components["schemas"]["ArtifactRef"] | null;
            status: components["schemas"]["CheckStatus"];
            tool: components["schemas"]["ToolInvocationRef"];
        };
        /**
         * CheckStatus
         * @enum {string}
         */
        CheckStatus: "passed" | "failed" | "skipped" | "error" | "suspected_flaky";
        /** CodeLocation */
        CodeLocation: {
            /** Content Hash */
            content_hash: string;
            /** End Line */
            end_line: number;
            /** Path */
            path: string;
            /** Start Line */
            start_line: number;
        };
        /** CoverageDelta */
        CoverageDelta: {
            /** Changed Branches */
            changed_branches: number;
            /** Changed Lines */
            changed_lines: number;
            /** Covered Changed Branches */
            covered_changed_branches: number;
            /** Covered Changed Lines */
            covered_changed_lines: number;
            /** Diff Branch Coverage */
            diff_branch_coverage: number;
            /** Diff Line Coverage */
            diff_line_coverage: number;
            /** Total Coverage Delta */
            total_coverage_delta: number;
        };
        /** CreateReviewRequest */
        CreateReviewRequest: {
            /** Base Sha */
            base_sha: string;
            budget: components["schemas"]["Budget"];
            /** Head Sha */
            head_sha: string;
            /** Policy Version */
            policy_version: string;
            repository_id: components["schemas"]["RepositoryId"];
            /** Strategies */
            strategies: string[];
            /** Workflow Version */
            workflow_version: string;
        };
        /** Evidence */
        Evidence: {
            artifact: components["schemas"]["ArtifactRef"];
            evidence_id: components["schemas"]["EvidenceId"];
            kind: components["schemas"]["EvidenceKind"];
            location?: components["schemas"]["CodeLocation"] | null;
            /** Strength */
            strength: number;
            /** Summary */
            summary: string;
            task_id: components["schemas"]["TaskId"];
            tenant_id: components["schemas"]["TenantId"];
        };
        /**
         * EvidenceId
         * Format: uuid
         */
        EvidenceId: string;
        /**
         * EvidenceKind
         * @enum {string}
         */
        EvidenceKind: "code" | "symbol" | "static_analysis" | "test_failure" | "runtime" | "advisory" | "human_confirmation";
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** HealthResponse */
        HealthResponse: {
            /** Status */
            status: string;
        };
        /**
         * IssueCategory
         * @enum {string}
         */
        IssueCategory: "correctness" | "security" | "performance" | "concurrency" | "reliability" | "maintainability";
        /**
         * IssueId
         * Format: uuid
         */
        IssueId: string;
        /** IssueListResponse */
        IssueListResponse: {
            /**
             * Issues
             * @default []
             */
            issues: components["schemas"]["ReviewIssue"][];
            task_id: components["schemas"]["TaskId"];
        };
        /**
         * IssueStatus
         * @enum {string}
         */
        IssueStatus: "hypothesis" | "grounded" | "accepted" | "rejected" | "fixed" | "human_review";
        /**
         * ModelInvocationId
         * Format: uuid
         */
        ModelInvocationId: string;
        /** ModelInvocationRef */
        ModelInvocationRef: {
            invocation_id: components["schemas"]["ModelInvocationId"];
            /** Model Name */
            model_name: string;
            /** Model Profile */
            model_profile: string;
            /** Prompt Id */
            prompt_id: string;
            /** Prompt Version */
            prompt_version: string;
        };
        /**
         * Novelty
         * @enum {string}
         */
        Novelty: "introduced" | "pre_existing" | "unknown";
        /** PatchCandidate */
        PatchCandidate: {
            /**
             * Assumptions
             * @default []
             */
            assumptions: string[];
            /** Base Sha */
            base_sha: string;
            candidate_id: components["schemas"]["CandidateId"];
            /** Changed Files */
            changed_files: string[];
            /** Changed Lines */
            changed_lines: number;
            diff: components["schemas"]["ArtifactRef"];
            generator: components["schemas"]["ModelInvocationRef"];
            /** Generator Version */
            generator_version: string;
            /** Hypothesis */
            hypothesis: string;
            /** Intent */
            intent: string;
            issue_id: components["schemas"]["IssueId"];
            /**
             * Risk Flags
             * @default []
             */
            risk_flags: string[];
            /** @default proposed */
            status: components["schemas"]["PatchCandidateStatus"];
            /** Target Blobs */
            target_blobs: components["schemas"]["TargetBlob"][];
            task_id: components["schemas"]["TaskId"];
            tenant_id: components["schemas"]["TenantId"];
        };
        /**
         * PatchCandidateStatus
         * @enum {string}
         */
        PatchCandidateStatus: "proposed" | "verification_pending" | "verified" | "rejected" | "superseded";
        /** PatchListResponse */
        PatchListResponse: {
            /**
             * Candidates
             * @default []
             */
            candidates: components["schemas"]["PatchCandidate"][];
            task_id: components["schemas"]["TaskId"];
        };
        /** ReportResponse */
        ReportResponse: {
            json_report: components["schemas"]["ArtifactRef"];
            markdown_report: components["schemas"]["ArtifactRef"];
            task_id: components["schemas"]["TaskId"];
        };
        /**
         * RepositoryId
         * Format: uuid
         */
        RepositoryId: string;
        /** ReviewAcceptedResponse */
        ReviewAcceptedResponse: {
            /** Idempotency Key */
            idempotency_key: string;
            status: components["schemas"]["TaskStatus"];
            task_id: components["schemas"]["TaskId"];
        };
        /** ReviewActionRequest */
        ReviewActionRequest: {
            /** Reason */
            reason: string;
        };
        /** ReviewIssue */
        ReviewIssue: {
            /**
             * Affected Symbols
             * @default []
             */
            affected_symbols: string[];
            category: components["schemas"]["IssueCategory"];
            /** Claim */
            claim: string;
            /** Confidence */
            confidence: number;
            /**
             * Counter Evidence
             * @default []
             */
            counter_evidence: components["schemas"]["Evidence"][];
            /**
             * Detector Versions
             * @default []
             */
            detector_versions: components["schemas"]["ToolInvocationRef"][];
            /** Evidence */
            evidence: components["schemas"]["Evidence"][];
            /** Fingerprint */
            fingerprint: string;
            /** Impact */
            impact: string;
            issue_id: components["schemas"]["IssueId"];
            location: components["schemas"]["CodeLocation"];
            novelty: components["schemas"]["Novelty"];
            /** Proposed Fix Intent */
            proposed_fix_intent?: string | null;
            severity: components["schemas"]["Severity"];
            status: components["schemas"]["IssueStatus"];
            task_id: components["schemas"]["TaskId"];
            tenant_id: components["schemas"]["TenantId"];
            /** Title */
            title: string;
        };
        /** ReviewTaskResponse */
        ReviewTaskResponse: {
            /** Base Sha */
            base_sha: string;
            /** Completed At */
            completed_at?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Head Sha */
            head_sha: string;
            repository_id: components["schemas"]["RepositoryId"];
            status: components["schemas"]["TaskStatus"];
            task_id: components["schemas"]["TaskId"];
            tenant_id: components["schemas"]["TenantId"];
            /** Version */
            version: number;
        };
        /**
         * Sensitivity
         * @enum {string}
         */
        Sensitivity: "public" | "internal" | "confidential" | "secret";
        /**
         * Severity
         * @enum {string}
         */
        Severity: "critical" | "high" | "medium" | "low" | "info";
        /** StaticAnalysisDelta */
        StaticAnalysisDelta: {
            /** Baseline Findings */
            baseline_findings: number;
            /** Candidate Findings */
            candidate_findings: number;
            /** New Findings */
            new_findings: number;
            /** Resolved Findings */
            resolved_findings: number;
        };
        /** TargetBlob */
        TargetBlob: {
            /** Blob Sha */
            blob_sha: string;
            /** Path */
            path: string;
        };
        /**
         * TaskId
         * Format: uuid
         */
        TaskId: string;
        /**
         * TaskStatus
         * @enum {string}
         */
        TaskStatus: "queued" | "running" | "waiting_approval" | "completed" | "failed" | "cancelled";
        /**
         * TenantId
         * Format: uuid
         */
        TenantId: string;
        /**
         * TestSemantic
         * @enum {string}
         */
        TestSemantic: "fail_to_pass" | "pass_to_pass" | "new_behavior";
        /** TestTransition */
        TestTransition: {
            base_status: components["schemas"]["CheckStatus"];
            candidate_status: components["schemas"]["CheckStatus"];
            semantic: components["schemas"]["TestSemantic"];
            /** Test Id */
            test_id: string;
        };
        /**
         * ToolInvocationId
         * Format: uuid
         */
        ToolInvocationId: string;
        /** ToolInvocationRef */
        ToolInvocationRef: {
            invocation_id: components["schemas"]["ToolInvocationId"];
            /** Tool Name */
            tool_name: string;
            /** Tool Version */
            tool_version: string;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
        /**
         * VerificationDecision
         * @enum {string}
         */
        VerificationDecision: "pass" | "fail" | "inconclusive" | "human_review" | "budget_exhausted";
        /**
         * VerificationFailureKind
         * @enum {string}
         */
        VerificationFailureKind: "infrastructure" | "test" | "patch" | "budget" | "cancelled" | "security" | "flaky";
        /**
         * VerificationId
         * Format: uuid
         */
        VerificationId: string;
        /** VerificationListResponse */
        VerificationListResponse: {
            /**
             * Results
             * @default []
             */
            results: components["schemas"]["VerificationResult"][];
            task_id: components["schemas"]["TaskId"];
        };
        /** VerificationResult */
        VerificationResult: {
            /** Base Sha */
            base_sha: string;
            baseline: components["schemas"]["ArtifactRef"];
            candidate_id: components["schemas"]["CandidateId"];
            /** Checks */
            checks: components["schemas"]["CheckResult"][];
            /**
             * Completed At
             * Format: date-time
             */
            completed_at: string;
            coverage?: components["schemas"]["CoverageDelta"] | null;
            decision: components["schemas"]["VerificationDecision"];
            failure_kind?: components["schemas"]["VerificationFailureKind"] | null;
            /**
             * Flaky Tests
             * @default []
             */
            flaky_tests: string[];
            /** Hard Gate Passed */
            hard_gate_passed: boolean;
            result: components["schemas"]["ArtifactRef"];
            /** Sandbox Image Digest */
            sandbox_image_digest: string;
            static_analysis?: components["schemas"]["StaticAnalysisDelta"] | null;
            task_id: components["schemas"]["TaskId"];
            tenant_id: components["schemas"]["TenantId"];
            test_plan: components["schemas"]["ArtifactRef"];
            /**
             * Test Transitions
             * @default []
             */
            test_transitions: components["schemas"]["TestTransition"][];
            verification_id: components["schemas"]["VerificationId"];
        };
        /** VersionResponse */
        VersionResponse: {
            /** Api Version */
            api_version: string;
            /** Contract Version */
            contract_version: string;
            /** Phase */
            phase: string;
        };
        /** WebhookAcceptedResponse */
        WebhookAcceptedResponse: {
            /** Delivery Id */
            delivery_id: string;
            /** Duplicate */
            duplicate: boolean;
            task_id: components["schemas"]["TaskId"];
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    downloadArtifact: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                artifact_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    createReview: {
        parameters: {
            query?: never;
            header: {
                "Idempotency-Key": string;
                "X-Tenant-ID": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateReviewRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewAcceptedResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getReview: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewTaskResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    streamReviewEvents: {
        parameters: {
            query?: {
                after?: string | null;
            };
            header: {
                "Last-Event-ID"?: string | null;
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listReviewIssues: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IssueListResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approveIssue: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
                issue_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewActionRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    rejectIssue: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
                issue_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewActionRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listPatchCandidates: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatchListResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getReviewReport: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listVerifications: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VerificationListResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    cancelReview: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CancelReviewRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewTaskResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    retryReview: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewTaskResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    ingestGitHubWebhook: {
        parameters: {
            query?: never;
            header: {
                "X-Tenant-ID": string;
                "X-GitHub-Delivery": string;
                "X-Hub-Signature-256": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["WebhookAcceptedResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    health: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    readiness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    version: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VersionResponse"];
                };
            };
        };
    };
}
