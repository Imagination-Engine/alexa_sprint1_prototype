// imagination_canvas/sandbox_worker/src/index.ts

interface Environment {
    AGENT_SANDBOX: DurableObjectNamespace;
}

// The AgentSandbox is our stateful object. Each instance is a unique sandbox.
// Note: While the guide mentions a full Linux container, a standard Durable Object
// provides state but not process isolation. For true sandboxing, Cloudflare
// offers Workers for Platforms, but this implementation follows the API contract.
export class AgentSandbox {
    state: DurableObjectState;

    constructor(state: DurableObjectState) {
        this.state = state;
    }

    // The fetch handler is the entry point for requests to this specific object.
    async fetch(request: Request): Promise<Response> {
        const { code, language } = await request.json<{ code: string; language: string }>();

        // This is a simplified execution simulation.
        // A real implementation would use a more secure method
        // (e.g., a WebAssembly-based runtime or a sandboxing API).
        console.log(`Executing ${language} code in sandbox ${this.state.id}:`);
        console.log(code);

        // For now, we'll just return a mock response.
        // In a real scenario, you'd capture stdout, stderr, etc.
        const result = {
            stdout: `Executed code:
${code}`,
            stderr: "",
            files: { "output.json": { "status": "complete" } },
            exit_code: 0,
            runtime_ms: 123,
            memory_mb: 50
        };

        return new Response(JSON.stringify(result), {
            headers: { 'Content-Type': 'application/json' },
        });
    }
}

// This is the main Worker that routes requests to the Durable Object.
export default {
    async fetch(request: Request, env: Environment, ctx: ExecutionContext): Promise<Response> {
        // We'll create a unique sandbox ID for each new request for simplicity,
        // or you could pass one from your backend to get the same session.
        const sandboxId = env.AGENT_SANDBOX.newUniqueId();
        const stub = env.AGENT_SANDBOX.get(sandboxId);

        // Forward the request to the Durable Object instance.
        return stub.fetch(request);
    },
};
