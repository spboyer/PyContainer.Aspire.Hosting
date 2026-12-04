using System.Reflection;
using System.Text.RegularExpressions;
using System.Xml.Linq;
using Aspire.Hosting;
using Xunit;

namespace PyContainer.Aspire.Hosting.Tests;

/// <summary>
/// Repository rules that would otherwise live as contributor prose. Each one fails with the fix to apply.
/// </summary>
public partial class RepositoryConventionTests
{
    private const string AspirePackage = "Aspire.Hosting.Python";

    private static readonly string s_root = FindRepositoryRoot();

    [Fact]
    public void PycontainerPinIsAFullCommitSha()
    {
        var pin = File.ReadAllText(Path.Combine(s_root, "eng", "pycontainer.ref")).Trim();

        Assert.True(CommitSha().IsMatch(pin), $"eng/pycontainer.ref must hold one 40-character lowercase commit SHA, found '{pin}'.");
    }

    [Fact]
    public void AspireVersionIsConsistent()
    {
        var library = PackageVersion("src/PyContainer.Aspire.Hosting/PyContainer.Aspire.Hosting.csproj");
        var appHost = XDocument.Load(Path.Combine(s_root, "samples/AppHost/AppHost.csproj"));
        var sdk = appHost.Root!.Attribute("Sdk")!.Value;
        var readme = ReadmeTestedAspireVersion().Match(File.ReadAllText(Path.Combine(s_root, "README.md")));

        Assert.Equal($"Aspire.AppHost.Sdk/{library}", sdk);
        Assert.Equal(library, PackageVersion("samples/AppHost/AppHost.csproj"));
        Assert.True(readme.Success, "README.md must state 'Tested with Aspire `<version>`'.");
        Assert.Equal(library, readme.Groups[1].Value);
    }

    [Fact]
    public void WorkflowActionsArePinnedToCommitShas()
    {
        var unpinned = Directory.EnumerateFiles(Path.Combine(s_root, ".github", "workflows"), "*.y*ml")
            .SelectMany(file => File.ReadLines(file).Select(line => (File: Path.GetFileName(file), Line: line.Trim())))
            .Where(entry => entry.Line.StartsWith("- uses:", StringComparison.Ordinal) || entry.Line.StartsWith("uses:", StringComparison.Ordinal))
            .Where(entry => !PinnedAction().IsMatch(entry.Line))
            .Select(entry => $"{entry.File}: {entry.Line}")
            .ToList();

        Assert.True(unpinned.Count == 0, "Pin actions to a full commit SHA with a version comment:\n" + string.Join('\n', unpinned));
    }

    [Fact]
    public void ReadmeDocumentsEveryPublicOption()
    {
        var readme = File.ReadAllText(Path.Combine(s_root, "README.md"));
        var start = readme.IndexOf("## Options", StringComparison.Ordinal);
        Assert.True(start >= 0, "README.md must keep an '## Options' section.");
        var end = readme.IndexOf("\n## ", start + 1, StringComparison.Ordinal);
        var section = end < 0 ? readme[start..] : readme[start..end];

        var missing = typeof(PyContainerBuildOptions)
            .GetProperties(BindingFlags.Public | BindingFlags.Instance)
            .Select(property => property.Name)
            .Where(name => !section.Contains($"`{name}`", StringComparison.Ordinal))
            .ToList();

        Assert.True(missing.Count == 0, "Add these PyContainerBuildOptions to the README Options table: " + string.Join(", ", missing));
    }

    private static string PackageVersion(string project) =>
        XDocument.Load(Path.Combine(s_root, project))
            .Descendants("PackageReference")
            .Single(reference => (string?)reference.Attribute("Include") == AspirePackage)
            .Attribute("Version")!.Value;

    private static string FindRepositoryRoot()
    {
        for (var directory = new DirectoryInfo(AppContext.BaseDirectory); directory is not null; directory = directory.Parent)
        {
            if (File.Exists(Path.Combine(directory.FullName, "eng", "pycontainer.ref")))
            {
                return directory.FullName;
            }
        }

        throw new InvalidOperationException("Repository root (containing eng/pycontainer.ref) not found.");
    }

    [GeneratedRegex("^[0-9a-f]{40}$")]
    private static partial Regex CommitSha();

    [GeneratedRegex(@"Tested with Aspire `([^`]+)`")]
    private static partial Regex ReadmeTestedAspireVersion();

    [GeneratedRegex(@"uses:\s*[^@\s]+@[0-9a-f]{40}\s+#\s*\S+")]
    private static partial Regex PinnedAction();
}
