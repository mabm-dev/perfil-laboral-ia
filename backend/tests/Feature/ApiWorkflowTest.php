<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class ApiWorkflowTest extends TestCase
{
    use RefreshDatabase;

    public function test_user_can_register_and_access_me(): void
    {
        $response = $this->postJson('/api/v1/register', [
            'name' => 'Miguel',
            'email' => 'miguel@example.com',
            'password' => 'password123',
        ]);

        $response->assertCreated()
            ->assertJsonStructure(['user' => ['id', 'name', 'email'], 'token']);

        $token = $response->json('token');

        $this->withHeader('Authorization', 'Bearer ' . $token)
            ->getJson('/api/v1/me')
            ->assertOk()
            ->assertJsonPath('email', 'miguel@example.com');
    }

    public function test_offers_crud_tracking_and_isolation(): void
    {
        $user = User::factory()->create();
        $otherUser = User::factory()->create();

        Sanctum::actingAs($user);

        $created = $this->postJson('/api/v1/offers', [
            'title' => 'Desarrollador Full Stack',
            'company' => 'Acme',
            'description' => 'PHP, Laravel, React y PostgreSQL',
        ])->assertCreated()
            ->assertJsonPath('status', 'saved');

        $offerId = $created->json('id');

        $this->patchJson("/api/v1/offers/{$offerId}", [
            'status' => 'interview',
            'notes' => 'Entrevista el lunes',
        ])->assertOk()
            ->assertJsonPath('status', 'interview')
            ->assertJsonPath('notes', 'Entrevista el lunes');

        Sanctum::actingAs($otherUser);

        $this->getJson("/api/v1/offers/{$offerId}")->assertForbidden();
        $this->patchJson("/api/v1/offers/{$offerId}", ['status' => 'rejected'])->assertForbidden();
        $this->deleteJson("/api/v1/offers/{$offerId}")->assertForbidden();

        Sanctum::actingAs($user);
        $this->deleteJson("/api/v1/offers/{$offerId}")->assertNoContent();
    }

    public function test_cv_upload_analysis_and_stats_workflow(): void
    {
        Storage::fake('local');

        Http::fake([
            '*/extract-text' => Http::response([
                'text' => 'Experiencia en PHP, Laravel, React y Git.',
                'characters' => 39,
            ], 200),
            '*/analyze' => Http::response([
                'match_percentage' => 75,
                'detected_skills' => ['PHP', 'Laravel', 'React'],
                'missing_skills' => ['Docker'],
                'recommendations' => ['Destaca tu experiencia con contenedores.'],
                'recommendation_source' => 'rules',
            ], 200),
        ]);

        $user = User::factory()->create();
        Sanctum::actingAs($user);

        $pdf = UploadedFile::fake()->create('mi-cv.pdf', 100, 'application/pdf');
        $cvResponse = $this->post('/api/v1/cvs', ['file' => $pdf], [
            'Accept' => 'application/json',
        ])->assertCreated();

        $cvId = $cvResponse->json('id');
        $cvPath = $cvResponse->json('path');
        Storage::assertExists($cvPath);

        $offerId = $this->postJson('/api/v1/offers', [
            'title' => 'Backend Laravel',
            'description' => 'PHP, Laravel, React y Docker',
            'status' => 'applied',
        ])->assertCreated()->json('id');

        $analysisId = $this->postJson('/api/v1/analyses', [
            'cv_id' => $cvId,
            'offer_id' => $offerId,
        ])->assertCreated()
            ->assertJsonPath('match_percentage', 75)
            ->assertJsonPath('status', 'completed')
            ->assertJsonPath('detected_skills', ['PHP', 'Laravel', 'React'])
            ->assertJsonPath('missing_skills', ['Docker'])
            ->json('id');

        $this->getJson('/api/v1/stats')
            ->assertOk()
            ->assertJsonPath('cvs_count', 1)
            ->assertJsonPath('offers_count', 1)
            ->assertJsonPath('analyses_count', 1)
            ->assertJsonPath('average_match', 75)
            ->assertJsonPath('offers_by_status.applied', 1);

        $this->deleteJson("/api/v1/analyses/{$analysisId}")->assertNoContent();
        $this->deleteJson("/api/v1/cvs/{$cvId}")->assertNoContent();
        Storage::assertMissing($cvPath);
    }

    public function test_ai_usage_endpoint_returns_openrouter_spend(): void
    {
        Http::fake([
            '*/llm-usage' => Http::response([
                'available' => true,
                'model' => 'deepseek/deepseek-v4.1-flash-1017',
                'usage_total' => 0.025,
                'usage_daily' => 0.004,
                'limit' => 5.0,
                'limit_remaining' => 4.975,
                'error' => null,
            ], 200),
        ]);

        $user = User::factory()->create();
        Sanctum::actingAs($user);

        $this->getJson('/api/v1/ai-usage')
            ->assertOk()
            ->assertJsonPath('available', true)
            ->assertJsonPath('model', 'deepseek/deepseek-v4.1-flash-1017')
            ->assertJsonPath('usage_total', 0.025)
            ->assertJsonPath('usage_daily', 0.004)
            ->assertJsonPath('limit_remaining', 4.975);
    }

    public function test_user_can_generate_cover_letter_for_analysis(): void
    {
        Http::fake([
            '*/generate-document' => Http::response([
                'type' => 'cover_letter',
                'content' => 'Carta de presentacion de prueba.',
                'source' => 'openrouter',
            ], 200),
        ]);

        $user = User::factory()->create();
        Sanctum::actingAs($user);

        $cv = $user->cvs()->create([
            'original_name' => 'cv.pdf',
            'path' => 'cvs/cv.pdf',
            'extracted_text' => 'Experiencia en PHP y Laravel.',
        ]);

        $offer = $user->offers()->create([
            'title' => 'Desarrollador Laravel',
            'company' => 'Acme',
            'description' => 'Buscamos Laravel y React.',
        ]);

        $analysis = $user->analyses()->create([
            'cv_id' => $cv->id,
            'offer_id' => $offer->id,
            'match_percentage' => 80,
            'detected_skills' => ['Laravel'],
            'missing_skills' => ['React'],
            'status' => 'completed',
        ]);

        $this->postJson("/api/v1/analyses/{$analysis->id}/document", [
            'type' => 'cover_letter',
        ])->assertOk()
            ->assertJsonPath('type', 'cover_letter')
            ->assertJsonPath('source', 'openrouter')
            ->assertJsonPath('content', 'Carta de presentacion de prueba.');

        $this->assertDatabaseHas('analyses', [
            'id' => $analysis->id,
            'cover_letter_text' => 'Carta de presentacion de prueba.',
        ]);
    }

    public function test_job_search_returns_filtered_arbeitnow_and_remotive_results(): void
    {
        Http::fake([
            'https://www.arbeitnow.com/*' => Http::response([
                'data' => [
                    [
                        'slug' => 'laravel-dev',
                        'title' => 'Senior Laravel Developer',
                        'company_name' => 'EuroTech',
                        'description' => '<p>PHP, Laravel y React en remoto.</p>',
                        'location' => 'Remote',
                        'remote' => true,
                        'url' => 'https://www.arbeitnow.com/jobs/laravel-dev',
                    ],
                    [
                        'slug' => 'java-dev',
                        'title' => 'Java Architect',
                        'company_name' => 'BankCorp',
                        'description' => '<p>Spring Boot en oficina.</p>',
                        'location' => 'Berlin',
                        'remote' => false,
                        'url' => 'https://www.arbeitnow.com/jobs/java-dev',
                    ],
                ],
            ], 200),
            'https://remotive.com/*' => Http::response([
                'jobs' => [
                    [
                        'id' => 42,
                        'title' => 'Remote Laravel Engineer',
                        'company_name' => 'RemoteLabs',
                        'description' => '<p>Laravel API y Vue.</p>',
                        'candidate_required_location' => 'Europe',
                        'url' => 'https://remotive.com/remote-jobs/42',
                    ],
                ],
            ], 200),
        ]);

        $user = User::factory()->create();
        Sanctum::actingAs($user);

        $this->getJson('/api/v1/job-search?q=laravel')
            ->assertOk()
            ->assertJsonPath('source', 'Arbeitnow + Remotive')
            ->assertJsonCount(2, 'results')
            ->assertJsonPath('results.0.title', 'Senior Laravel Developer')
            ->assertJsonPath('results.1.source', 'Remotive');
    }

    public function test_compare_cvs_ranks_best_match_first(): void
    {
        Http::fakeSequence('*/analyze')
            ->push(['match_percentage' => 40, 'detected_skills' => ['PHP'], 'missing_skills' => ['Laravel', 'React']])
            ->push(['match_percentage' => 90, 'detected_skills' => ['PHP', 'Laravel', 'React'], 'missing_skills' => []]);

        $user = User::factory()->create();
        Sanctum::actingAs($user);

        $user->cvs()->create([
            'original_name' => 'cv_basico.pdf',
            'path' => 'cvs/basico.pdf',
            'extracted_text' => 'Solo PHP.',
        ]);
        $user->cvs()->create([
            'original_name' => 'cv_completo.pdf',
            'path' => 'cvs/completo.pdf',
            'extracted_text' => 'PHP, Laravel y React.',
        ]);

        $offer = $user->offers()->create([
            'title' => 'Full Stack',
            'description' => 'PHP, Laravel y React.',
        ]);

        $this->postJson('/api/v1/analyses/compare', ['offer_id' => $offer->id])
            ->assertOk()
            ->assertJsonCount(2, 'ranking')
            ->assertJsonPath('ranking.0.match_percentage', 90)
            ->assertJsonPath('ranking.1.match_percentage', 40);
    }
}
