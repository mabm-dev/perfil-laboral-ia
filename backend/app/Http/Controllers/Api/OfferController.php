<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\Offer;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;

class OfferController extends Controller
{
    public const VALID_STATUSES = ['saved', 'applied', 'interview', 'rejected', 'offer'];

    public function index(Request $request)
    {
        return $request->user()->offers()->latest()->get();
    }

    public function store(Request $request)
    {
        $validated = $request->validate([
            'title' => ['required', 'string', 'max:255'],
            'company' => ['nullable', 'string', 'max:255'],
            'description' => ['required', 'string'],
            'status' => ['nullable', 'string', Rule::in(self::VALID_STATUSES)],
            'notes' => ['nullable', 'string'],
            'applied_at' => ['nullable', 'date'],
        ]);

        $validated['status'] = $validated['status'] ?? 'saved';
        if ($validated['status'] === 'applied' && empty($validated['applied_at'])) {
            $validated['applied_at'] = now()->toDateString();
        }

        $offer = $request->user()->offers()->create($validated);

        return response()->json($offer, 201);
    }

    public function show(Request $request, Offer $offer)
    {
        abort_if($offer->user_id !== $request->user()->id, 403);

        return $offer;
    }

    public function update(Request $request, Offer $offer)
    {
        abort_if($offer->user_id !== $request->user()->id, 403);

        $validated = $request->validate([
            'title' => ['sometimes', 'required', 'string', 'max:255'],
            'company' => ['sometimes', 'nullable', 'string', 'max:255'],
            'description' => ['sometimes', 'required', 'string'],
            'status' => ['sometimes', 'required', 'string', Rule::in(self::VALID_STATUSES)],
            'notes' => ['sometimes', 'nullable', 'string'],
            'applied_at' => ['sometimes', 'nullable', 'date'],
        ]);

        if (($validated['status'] ?? null) === 'applied' && empty($validated['applied_at']) && ! $offer->applied_at) {
            $validated['applied_at'] = now()->toDateString();
        }

        $offer->update($validated);

        return $offer;
    }

    public function destroy(Request $request, Offer $offer)
    {
        abort_if($offer->user_id !== $request->user()->id, 403);

        $offer->delete();

        return response()->noContent();
    }
}
