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

    private static readonly string[] s_sourceDirectories = ["src", "tests", "samples"];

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

    [Fact]
    public void AnalyzerPolicyIsEnforcedInBuild()
    {
        var props = XDocument.Load(Path.Combine(s_root, "Directory.Build.props"));
        string? Property(XDocument document, string name) => document.Descendants(name).LastOrDefault()?.Value.Trim();
        var library = XDocument.Load(Path.Combine(s_root, "src/PyContainer.Aspire.Hosting/PyContainer.Aspire.Hosting.csproj"));
        var editorConfig = File.ReadAllText(Path.Combine(s_root, ".editorconfig"));

        Assert.Equal("true", Property(props, "TreatWarningsAsErrors"));
        Assert.Equal("true", Property(props, "EnforceCodeStyleInBuild"));
        Assert.Equal("latest-recommended", Property(props, "AnalysisLevel"));
        Assert.Equal("true", Property(library, "GenerateDocumentationFile"));
        Assert.DoesNotContain("CS1591", Property(library, "NoWarn") ?? string.Empty, StringComparison.Ordinal);
        Assert.Contains("dotnet_diagnostic.IDE0079.severity = error", editorConfig, StringComparison.Ordinal);
    }

    [Fact]
    public void SourceCommentsFollowThePolicy()
    {
        var violations = SourceFiles()
            .SelectMany(file => CommentPolicyViolations(File.ReadAllLines(file))
                .Select(violation => $"{Path.GetRelativePath(s_root, file)}:{violation}"))
            .ToList();

        Assert.True(violations.Count == 0, string.Join('\n', violations));
    }

    [Theory]
    [InlineData("#pragma warning disable CA1848 // Hot path measured in #12.")]
    [InlineData("#pragma warning disable CA1848, CA2254 // Interop shape is fixed upstream, see https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/7")]
    [InlineData("[SuppressMessage(\"Performance\", \"CA1848\", Justification = \"Called once per publish; see #12.\")]")]
    [InlineData("[SuppressMessage(\"Performance\", \"CA1848\",\n    Justification = \"Called once per publish; see #12.\")]")]
    [InlineData("// Aspire keeps this internal, so read it by shape.")]
    [InlineData("// TODO(#42): drop once Aspire exposes the annotation.")]
    [InlineData("// TODO: remove after https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/42")]
    [InlineData("/// <summary>Public API docs stay.</summary>")]
    [InlineData("var url = \"https://example.com\"; // trailing why")]
    [InlineData("var marker = \"// TODO\";")]
    [InlineData("var quote = '\"'; // TODO(#42): handle escapes")]
    public void CommentPolicyAccepts(string source) => Assert.Empty(CommentPolicyViolations(source.Split('\n')));

    [Theory]
    [InlineData("#pragma warning disable")]
    [InlineData("#pragma warning disable CA1848")]
    [InlineData("#pragma warning disable CA1848 //")]
    [InlineData("#pragma warning disable CA1848 // Hot path, no tracking issue.")]
    [InlineData("[SuppressMessage(\"Performance\", \"CA1848\")]")]
    [InlineData("[SuppressMessage(\"Performance\", \"CA1848\", Justification = \"Called once per publish.\")]")]
    [InlineData("[SuppressMessage(\"Performance\",\n    \"CA1848\")]")]
    [InlineData("[assembly: SuppressMessage(\"Performance\", \"CA1848\", Justification = \"\")]")]
    [InlineData("[UnconditionalSuppressMessage(\"Trimming\", \"IL2026\")]")]
    [InlineData("// TODO: clean this up")]
    [InlineData("// FIXME later")]
    [InlineData("// HACK: works around a crash")]
    [InlineData("DoWork(); // TODO: revisit this")]
    [InlineData("// var options = new PyContainerBuildOptions();")]
    [InlineData("// if (push) {")]
    [InlineData("//}")]
    public void CommentPolicyRejects(string source) => Assert.NotEmpty(CommentPolicyViolations(source.Split('\n')));

    internal static IEnumerable<string> CommentPolicyViolations(IReadOnlyList<string> lines)
    {
        for (var index = 0; index < lines.Count; index++)
        {
            var number = index + 1;
            var text = lines[index].Trim();
            if (SuppressMessageAttribute().IsMatch(text))
            {
                while (!text.Contains(")]", StringComparison.Ordinal) && index + 1 < lines.Count)
                {
                    text += " " + lines[++index].Trim();
                }
            }

            if (CommentPolicyViolation(text) is { } problem)
            {
                yield return $"{number}: {problem}";
            }
        }
    }

    private static string? CommentPolicyViolation(string text)
    {
        if (text.StartsWith("#pragma warning disable", StringComparison.Ordinal))
        {
            var pragma = JustifiedPragma().Match(text);
            return pragma.Success && IssueLink().IsMatch(pragma.Groups["reason"].Value)
                ? null
                : "#pragma warning disable must name diagnostic IDs and give a reason with an issue link: '#pragma warning disable CA1234 // why, #123'.";
        }

        if (SuppressMessageAttribute().IsMatch(text))
        {
            var justification = Justification().Match(text);
            return justification.Success && IssueLink().IsMatch(justification.Groups["reason"].Value)
                ? null
                : "[SuppressMessage] needs Justification = \"why, #123\" with an issue link.";
        }

        if (text.StartsWith("///", StringComparison.Ordinal) || Comment(text) is not { } comment)
        {
            return null;
        }

        var body = comment.Text[2..].Trim();
        if (UntrackedMarker().IsMatch(body) && !IssueLink().IsMatch(body))
        {
            return "TODO/FIXME/HACK comments must link an issue (#123 or an issues URL), or become an issue instead.";
        }

        return comment.Start == 0 && CommentedOutCode().IsMatch(body)
            ? "Delete commented-out code; git history keeps it."
            : null;
    }

    private static (int Start, string Text)? Comment(string text)
    {
        var inString = false;
        for (var i = 0; i < text.Length - 1; i++)
        {
            var c = text[i];
            if (inString)
            {
                if (c == '\\')
                {
                    i++;
                }
                else if (c == '"')
                {
                    inString = false;
                }
            }
            else if (c == '"')
            {
                inString = true;
            }
            else if (c == '\'')
            {
                var close = text.IndexOf('\'', i + (text[i + 1] == '\\' ? 3 : 2));
                if (close < 0)
                {
                    return null;
                }

                i = close;
            }
            else if (c == '/' && text[i + 1] == '/')
            {
                return (i, text[i..]);
            }
        }

        return null;
    }
    private static IEnumerable<string> SourceFiles() =>
        s_sourceDirectories
            .Select(directory => Path.Combine(s_root, directory))
            .Where(Directory.Exists)
            .SelectMany(directory => Directory.EnumerateFiles(directory, "*.cs", SearchOption.AllDirectories))
            .Where(file => !file.Split(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
                .Any(part => part is "bin" or "obj"));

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

    [GeneratedRegex(@"^#pragma warning disable\s+[A-Za-z]+\d+(\s*,\s*[A-Za-z]+\d+)*\s*//\s*(?<reason>\S.*)$")]
    private static partial Regex JustifiedPragma();

    [GeneratedRegex(@"^\[\s*(assembly:\s*|module:\s*)?(System\.Diagnostics\.CodeAnalysis\.)?(Unconditional)?SuppressMessage(Attribute)?\s*\(")]
    private static partial Regex SuppressMessageAttribute();

    [GeneratedRegex(@"Justification\s*=\s*""(?<reason>[^""]*)""")]
    private static partial Regex Justification();

    [GeneratedRegex(@"\b(TODO|FIXME|HACK)\b", RegexOptions.IgnoreCase)]
    private static partial Regex UntrackedMarker();

    [GeneratedRegex(@"#\d+|https://github\.com/[^/\s]+/[^/\s]+/issues/\d+")]
    private static partial Regex IssueLink();

    [GeneratedRegex(@"[;{}]$|^(var|if|else|for|foreach|while|return|await|using|public|private|internal|protected|static|new|throw)\b.*[;({)]$")]
    private static partial Regex CommentedOutCode();
}
