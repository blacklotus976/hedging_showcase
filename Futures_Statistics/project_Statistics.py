from Futures_Statistics.secrets_config import SECRETS
import os
from datetime import datetime
from github import Github


def count_lines_in_file(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
        return sum(1 for _ in file)


def count_lines_in_project(directory):
    total_lines = 0
    total_files = 0
    total_folders = 0
    max_depth = 0
    line_counts = []

    for root, _, files in os.walk(directory):
        depth = root[len(directory):].count(os.sep)
        max_depth = max(max_depth, depth)
        total_folders += 1
        for file in files:
            # if file.endswith('.py'):  # Count only Python files
            file_path = os.path.join(root, file)
            lines = count_lines_in_file(file_path)
            total_lines += lines
            line_counts.append(lines)
            total_files += 1

    avg_density = total_lines / total_files if total_files else 0
    max_density = max(line_counts) if line_counts else 0
    min_density = min(line_counts) if line_counts else 0

    return total_lines, total_folders, max_depth, avg_density, max_density, min_density



def get_github_insights(repo_owner, repo_name, token):
    git = Github(token)
    repo = git.get_repo(f"{repo_owner}/{repo_name}")
    contributors = repo.get_contributors()
    total_commits = sum(contributor.contributions for contributor in contributors)
    commits_per_contributor = {contributor.login: contributor.contributions for contributor in contributors}

    # Get first and latest commit dates
    commits = repo.get_commits()
    first_commit_date = commits.reversed[0].commit.author.date if commits.totalCount > 0 else None
    latest_commit_date = commits[0].commit.author.date if commits.totalCount > 0 else None

    # Get number of branches
    branches = repo.get_branches()
    branch_count = branches.totalCount

    return {
        "total_commits": total_commits,
        "commits_per_contributor": commits_per_contributor,
        "first_commit_date": first_commit_date,
        "latest_commit_date": latest_commit_date,
        "branch_count": branch_count
    }


def log_lines_count(log_file, directory, repo_owner, repo_name, token, comment=None):
    total_lines, total_folders, max_depth, avg_density, max_density, min_density = count_lines_in_project(directory)
    # github_insights = get_github_insights(repo_owner, repo_name, token)
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(log_file, 'a') as file:
        file.write(f'\nLog created at : {current_time} --Comment:{comment if comment is not None else 'NotUsedInThisUpdate'}\n')
        file.write(f"\tProject Insights:\n")
        file.write(f'\t\tTotal number of lines in the project: {total_lines}\n')
        file.write(f'\t\tTotal number of folders: {total_folders}\n')
        file.write(f'\t\tDeepest depth of folders: {max_depth}\n')
        file.write(f'\t\tAverage density of lines in a file: {avg_density}\n')
        file.write(f'\t\tMaximum density of lines in a file: {max_density}\n')
        file.write(f'\t\tMinimum density of lines in a file: {min_density}\n')
        file.write(f"\tGitHub Insights:\n")
        # file.write(f'\t\tTotal number of commits: {github_insights["total_commits"]}\n')
        # file.write(f'\t\tFirst commit date: {github_insights["first_commit_date"]}\n')
        # file.write(f'\t\tLatest commit date: {github_insights["latest_commit_date"]}\n')
        # file.write(f'\t\tNumber of branches: {github_insights["branch_count"]}\n')
        file.write(f'\t\tCommits per contributor:\n')
        # for contributor, commits in github_insights["commits_per_contributor"].items():
        #     file.write(f'\t\t\tContributor: {contributor}, Commits: {commits}\n')


project_directory = 'C:/Users/james/PycharmProjects/LEPP/AUDIO_ENGINE_CPP/src' #'C:/Users/james/PyCharmProjects/hedging/Futures_Statistics'  # Replace with the path to your project directory
log_file = 'PROGRESS.txt'  # Replace with the path to your log file
repo_owner = 'blacklotus976'  # Replace with the GitHub repository owner
repo_name = 'hedging'  # Replace with the GitHub repository name
token = SECRETS["GITHUB_TOKEN"]  # Replace with your GitHub personal access token
log_lines_count(log_file, project_directory, repo_owner, repo_name, token, comment='Summer End Update')