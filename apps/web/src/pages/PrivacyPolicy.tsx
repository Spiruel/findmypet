export default function PrivacyPolicy() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <h1 className="text-3xl font-bold mb-8">Privacy Policy</h1>
      
      <div className="prose prose-indigo max-w-none">
        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">Overview</h2>
          <p className="text-gray-600 mb-4">
            FindMyPet is committed to protecting your privacy. This Privacy Policy explains how we collect, use, 
            and safeguard your personal information when you use our pet finding service.
          </p>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">Information We Collect</h2>
          
          <h3 className="text-xl font-medium mb-2">Contact Information</h3>
          <p className="text-gray-600 mb-4">
            We collect contact information (email and/or phone number) only when you submit a lost or found pet report. 
            This information is used solely to:
          </p>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>Enable potential pet matches to contact you</li>
            <li>Send you notifications about potential matches</li>
            <li>Verify report authenticity</li>
          </ul>

          <h3 className="text-xl font-medium mb-2">Location Data</h3>
          <p className="text-gray-600 mb-4">
            When you submit a report, we collect and store:
          </p>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>The general location where the pet was lost or found</li>
            <li>Approximate coordinates to help with location-based searching</li>
          </ul>

          <h3 className="text-xl font-medium mb-2">Pet Images</h3>
          <p className="text-gray-600 mb-4">
            The images you upload are processed in the following way:
          </p>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>Images are stored securely in our cloud storage</li>
            <li>Face detection and alignment is performed to improve matching accuracy</li>
            <li>Numerical embeddings are generated for pet matching</li>
            <li>Original images are only displayed to users when a potential match is found</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">How We Use Your Information</h2>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>Contact information is only shared when a potential match is found</li>
            <li>Location data is used to prioritise matches in your area</li>
            <li>Pet images and their embeddings are used solely for matching purposes</li>
            <li>We never sell your personal information to third parties</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">Data Retention</h2>
          <p className="text-gray-600 mb-4">
            We retain your information for the following periods:
          </p>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>Contact information: Until you request removal or the pet is found</li>
            <li>Pet images: Until you request removal or the pet is found</li>
            <li>Location data: Until you request removal or the pet is found</li>
          </ul>
        </section>

        <section className="mb-8">
          <h2 className="text-2xl font-semibold mb-4">Your Rights</h2>
          <p className="text-gray-600 mb-4">
            You have the right to:
          </p>
          <ul className="list-disc pl-6 text-gray-600 mb-6">
            <li>Request access to your personal information</li>
            <li>Request correction of your personal information</li>
            <li>Request deletion of your personal information</li>
            <li>Withdraw your consent at any time</li>
          </ul>
        </section>

        <section>
          <h2 className="text-2xl font-semibold mb-4">Contact Us</h2>
          <p className="text-gray-600">
            If you have any questions about this Privacy Policy, please contact us at:
            <br />
            <a href="mailto:privacy@findmypet.com" className="text-indigo-600 hover:text-indigo-800">
              contact@findmypet.ai
            </a>
          </p>
        </section>
      </div>
    </div>
  );
} 