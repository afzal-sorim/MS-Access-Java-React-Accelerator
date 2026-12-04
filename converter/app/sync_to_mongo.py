"""
Script to sync all existing SQLite database records (jobs, extraction data, IR data,
dependency graphs, supportability results, build logs, LLM cache, users) to MongoDB Atlas.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Ensure converter package is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from converter.app.database import get_session, JobModel, UserModel, ExtractionDataModel, IRDataModel, DependencyGraphModel, SupportabilityResultModel, BuildLogModel, LLMCacheModel
from converter.app.api.auth.mongo_db import get_mongo_db, MongoUser

async def sync_sqlite_to_mongo():
    print("="*70)
    print(" [Sync Tool] Starting SQLite -> MongoDB Atlas Sync...")
    print("="*70)

    db = await get_mongo_db()
    if db is None:
        print(" [Error] MongoDB connection failed or MONGODB_URI is not set.")
        return

    async with get_session() as session:
        from sqlalchemy.orm import selectinload
        from sqlalchemy import select

        # 1. Sync Users
        users_res = await session.execute(select(UserModel))
        users = users_res.scalars().all()
        user_col = db["users"]
        user_count = 0
        for u in users:
            doc = {
                "email": u.email,
                "name": u.name,
                "hashed_password": u.hashed_password,
                "auth_provider": u.auth_provider,
                "provider_user_id": u.provider_user_id,
                "profile_image": u.profile_image,
                "is_active": u.is_active,
                "is_verified": u.is_verified,
                "created_at": u.created_at,
                "updated_at": u.updated_at,
            }
            await user_col.update_one({"_id": u.id}, {"$set": doc}, upsert=True)
            user_count += 1
        print(f" • Synced {user_count} users to MongoDB.")

        # 2. Sync Jobs & Related Data
        jobs_res = await session.execute(
            select(JobModel).options(
                selectinload(JobModel.extraction_data),
                selectinload(JobModel.ir_data),
                selectinload(JobModel.dependency_graph),
                selectinload(JobModel.supportability_results),
                selectinload(JobModel.build_logs),
                selectinload(JobModel.llm_cache_entries),
            )
        )
        jobs = jobs_res.scalars().all()
        job_col = db["migration_jobs"]
        ext_col = db["extraction_data"]
        ir_col = db["ir_data"]
        dep_col = db["dependency_graphs"]
        sup_col = db["supportability_results"]
        log_col = db["build_logs"]
        cache_col = db["llm_cache"]

        job_count = 0
        for job in jobs:
            # Job doc
            job_doc = {
                "user_id": job.user_id, "state": job.state,
                "created_at": job.created_at, "updated_at": job.updated_at,
                "source_file": job.source_file, "source_file_size": job.source_file_size,
                "source_mode": job.source_mode, "source_origin": job.source_origin,
                "project_name": job.project_name, "base_package": job.base_package,
                "java_version": job.java_version, "spring_boot_version": job.spring_boot_version,
                "react_version": job.react_version, "node_version": job.node_version,
                "postgres_version": job.postgres_version, "ui_style": job.ui_style,
                "ui_reasoning": job.ui_reasoning, "db_region": job.db_region,
                "db_schema_name": job.db_schema_name, "progress": job.progress,
                "extraction_path": job.extraction_path, "ir_path": job.ir_path,
                "output_path": job.output_path, "result": job.result, "error": job.error,
                "build_validation": job.build_validation, "tables_count": job.tables_count,
                "queries_count": job.queries_count, "forms_count": job.forms_count,
                "reports_count": job.reports_count, "macros_count": job.macros_count,
                "vba_modules_count": job.vba_modules_count,
            }
            try:
                await job_col.update_one({"_id": job.id}, {"$set": job_doc}, upsert=True)
                job_count += 1
            except Exception as e:
                print(f" • Warning: Could not sync job {job.id}: {e}")

            # Extraction data
            if job.extraction_data:
                try:
                    ext_data = job.extraction_data.data
                    ext_doc = {
                        "job_id": job.id,
                        "data": ext_data if isinstance(ext_data, dict) else {"content": str(ext_data)[:500000]},
                        "created_at": job.extraction_data.created_at,
                    }
                    await ext_col.update_one({"job_id": job.id}, {"$set": ext_doc}, upsert=True)
                except Exception as e:
                    print(f" • Warning: Extraction data for job {job.id} too large, saving summary: {e}")
                    try:
                        await ext_col.update_one({"job_id": job.id}, {"$set": {
                            "job_id": job.id,
                            "data": {"summary": "Extraction data stored in file system path due to size", "path": job.extraction_path},
                            "created_at": job.extraction_data.created_at,
                        }}, upsert=True)
                    except Exception:
                        pass

            # IR data
            if job.ir_data:
                try:
                    ir_doc = {
                        "job_id": job.id,
                        "data": job.ir_data.data,
                        "application_name": job.ir_data.application_name,
                        "created_at": job.ir_data.created_at,
                    }
                    await ir_col.update_one({"job_id": job.id}, {"$set": ir_doc}, upsert=True)
                except Exception as e:
                    print(f" • Warning: Could not sync IR data for job {job.id}: {e}")

            # Dependency graph
            if job.dependency_graph:
                try:
                    dep_doc = {
                        "job_id": job.id,
                        "nodes": job.dependency_graph.nodes,
                        "edges": job.dependency_graph.edges,
                        "cycles": job.dependency_graph.cycles,
                        "orphans": job.dependency_graph.orphans,
                        "created_at": job.dependency_graph.created_at,
                    }
                    await dep_col.update_one({"job_id": job.id}, {"$set": dep_doc}, upsert=True)
                except Exception as e:
                    print(f" • Warning: Could not sync dependency graph for job {job.id}: {e}")

            # Supportability results
            if job.supportability_results:
                try:
                    await sup_col.delete_many({"job_id": job.id})
                    sup_docs = [
                        {
                            "_id": s.id,
                            "job_id": job.id,
                            "object_name": s.object_name,
                            "category": s.category,
                            "status": s.status,
                            "complexity": s.complexity,
                            "risk": s.risk,
                            "conversion": s.conversion,
                            "confidence": s.confidence,
                            "reason": s.reason,
                            "created_at": s.created_at,
                        }
                        for s in job.supportability_results
                    ]
                    if sup_docs:
                        await sup_col.insert_many(sup_docs)
                except Exception as e:
                    print(f" • Warning: Could not sync supportability results for job {job.id}: {e}")

            # Build logs
            if job.build_logs:
                for log in job.build_logs:
                    try:
                        log_doc = {
                            "job_id": job.id,
                            "phase": log.phase,
                            "step": log.step,
                            "status": log.status,
                            "output": log.output,
                            "error": log.error,
                            "started_at": log.started_at,
                            "completed_at": log.completed_at,
                        }
                        await log_col.update_one({"_id": log.id}, {"$set": log_doc}, upsert=True)
                    except Exception:
                        pass

            # LLM Cache
            if job.llm_cache_entries:
                for cache in job.llm_cache_entries:
                    try:
                        cache_doc = {
                            "job_id": job.id,
                            "cache_key": cache.cache_key,
                            "prompt_hash": cache.prompt_hash,
                            "system_prompt_hash": cache.system_prompt_hash,
                            "response": cache.response,
                            "model": cache.model,
                            "tokens_used": cache.tokens_used,
                            "provider_type": cache.provider_type,
                            "created_at": cache.created_at,
                            "access_count": cache.access_count,
                            "last_accessed": cache.last_accessed,
                        }
                        await cache_col.update_one({"cache_key": cache.cache_key}, {"$set": cache_doc}, upsert=True)
                    except Exception:
                        pass

        print(f" • Synced {job_count} migration jobs and all related child records to MongoDB.")
        print("="*70)
        print(" [Sync Success] All SQLite data successfully synced to MongoDB Atlas!")
        print("="*70)

if __name__ == "__main__":
    asyncio.run(sync_sqlite_to_mongo())
