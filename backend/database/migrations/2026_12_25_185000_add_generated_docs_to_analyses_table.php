<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('analyses', function (Blueprint $table) {
            $table->text('summary_text')->nullable()->after('recommendations');
            $table->longText('cover_letter_text')->nullable()->after('summary_text');
        });
    }

    public function down(): void
    {
        Schema::table('analyses', function (Blueprint $table) {
            $table->dropColumn(['summary_text', 'cover_letter_text']);
        });
    }
};
